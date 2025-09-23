"""
BMI Chat Application - Chat Service

This module provides the core chat functionality with RAG (Retrieval Augmented Generation).
Combines document retrieval with OpenAI GPT-5 for intelligent, context-aware responses.
"""

import json
import time
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from uuid import uuid4

from openai import AsyncOpenAI
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.core.exceptions import ChatError, OpenAIError, ValidationError
from app.models import User, ChatSession, ChatMessage, MessageRole, ChatSessionStatus
from app.services.retrieval_service import RetrievalService
from app.services.metrics_service import metrics_service


class ChatService:
    """
    Core chat service with RAG (Retrieval Augmented Generation).

    Provides intelligent responses by combining document retrieval
    with OpenAI GPT-5 for context-aware conversations with enhanced reasoning.
    """
    
    def __init__(self):
        self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.retrieval_service = RetrievalService()
        self.model = settings.openai_model  # GPT-5
        self.temperature = settings.openai_temperature
        self.max_tokens = settings.openai_max_tokens

        # GPT-5 specific parameters
        self.reasoning_effort = settings.reasoning_effort
        self.verbosity = settings.verbosity
    
    async def process_chat_message(
        self,
        message: str,
        session_id: str,
        db_session: AsyncSession,
        user_id: Optional[str] = None,
        keywords_filter: Optional[List[str]] = None,
        use_history: bool = True,
        max_context_chunks: int = None,
        tenant_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a chat message and generate an AI response.
        
        Args:
            message: User message text
            session_id: Chat session ID
            db_session: Database session
            user_id: Optional user ID
            keywords_filter: Optional keywords for document filtering
            use_history: Whether to include chat history in context
            max_context_chunks: Maximum number of context chunks to retrieve
            
        Returns:
            Dict with response and metadata
        """
        start_time = time.time()
        
        try:
            logger.info(f"💬 Processing chat message: {message[:50]}...")
            
            # Validate input
            if not message.strip():
                raise ValidationError("Message cannot be empty")
            
            # Resolve tenant_id from existing session if not provided
            if not tenant_id:
                existing_session = await db_session.get(ChatSession, session_id)
                if existing_session and existing_session.tenant_id:
                    tenant_id = existing_session.tenant_id

            # Get or create user and session
            user, chat_session = await self._get_or_create_session(
                session_id, user_id, db_session, tenant_id
            )
            
            # Save user message
            user_message = await self._save_user_message(
                message, chat_session, db_session
            )
            
            # Retrieve relevant context
            retrieval_start_time = time.time()
            _ctx = await self._retrieve_context(
                message, keywords_filter, max_context_chunks, db_session, tenant_id
            )
            # Backward-compatible handling if tuple was returned
            if isinstance(_ctx, tuple):
                context_chunks, retrieval_strategy = _ctx
            else:
                context_chunks = _ctx
                retrieval_strategy = "hybrid"
            retrieval_time = (time.time() - retrieval_start_time) * 1000
            
            # Get chat history if requested
            chat_history = []
            if use_history:
                chat_history = await self._get_chat_history(chat_session, db_session)
            
            # Generate AI response with adaptive strategy
            ai_response, response_metadata = await self._generate_ai_response(
                message, context_chunks, chat_history, retrieval_strategy
            )
            
            # Save AI response
            ai_message = await self._save_ai_message(
                ai_response, chat_session, response_metadata, context_chunks, db_session
            )
            
            # Update session statistics
            await self._update_session_stats(
                chat_session, response_metadata, db_session
            )

            # Record metrics
            metrics_service.record_retrieval(
                query=message,
                strategy=retrieval_strategy,
                chunks=context_chunks,
                response_time_ms=retrieval_time,
                reranking_enabled=settings.enable_reranking
            )
            
            # Calculate response time
            response_time = (time.time() - start_time) * 1000
            
            # Prepare response
            response = {
                "message": ai_response,
                "session_id": session_id,
                "message_id": ai_message.id,
                "timestamp": datetime.utcnow().isoformat(),
                "response_time_ms": round(response_time, 2),
                "tokens_used": response_metadata.get("tokens_used", 0),
                "sources": [
                    {
                        "document_id": chunk.get("document_info", {}).get("id"),
                        "filename": chunk.get("document_info", {}).get("filename"),
                        "chunk_type": chunk.get("chunk_type"),
                        "relevance_score": chunk.get("score", 0.0),
                        "rerank_score": chunk.get("rerank_score"),
                        "combined_score": chunk.get("combined_score")
                    }
                    for chunk in context_chunks
                ],
                "context_used": len(context_chunks),
                "retrieval_strategy": retrieval_strategy,
                "has_history": len(chat_history) > 0
            }
            
            logger.info(f"✅ Chat response generated in {response_time:.2f}ms")
            return response
            
        except Exception as e:
            logger.error(f"❌ Chat processing failed: {str(e)}")

            # Re-raise validation errors directly for tests
            if isinstance(e, ValidationError):
                raise

            # Try to save error message
            try:
                if 'chat_session' in locals():
                    await self._save_error_message(str(e), chat_session, db_session)
            except Exception:
                pass

            raise ChatError(f"Failed to process chat message: {str(e)}")
    
    async def _get_or_create_session(
        self,
        session_id: str,
        user_id: Optional[str],
        db_session: AsyncSession,
        tenant_id: Optional[str] = None
    ) -> Tuple[User, ChatSession]:
        """Get or create user and chat session."""
        from sqlalchemy import select

        # Get or create user
        if user_id:
            # Try to get user by ID first
            user = await db_session.get(User, user_id)
            if not user:
                # Check if user exists by session_id
                query = select(User).where(User.session_id == session_id)
                result = await db_session.execute(query)
                user = result.scalar_one_or_none()
                if asyncio.iscoroutine(user):
                    user = await user

                if not user:
                    user = User(
                        id=user_id,
                        tenant_id=tenant_id,
                        session_id=session_id,
                        preferred_language="fr"
                    )
                    db_session.add(user)
        else:
            # Try to get existing user by session_id first
            query = select(User).where(User.session_id == session_id)
            result = await db_session.execute(query)
            user = result.scalar_one_or_none()
            if asyncio.iscoroutine(user):
                user = await user

            if not user:
                # Create anonymous user
                user = User(
                    id=str(uuid4()),
                    tenant_id=tenant_id,
                    session_id=session_id,
                    preferred_language="fr"
                )
                db_session.add(user)

        # Get or create chat session
        chat_session = await db_session.get(ChatSession, session_id)
        if not chat_session:
            chat_session = ChatSession(
                id=session_id,
                tenant_id=tenant_id,
                user_id=user.id,
                model_name=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                status=ChatSessionStatus.ACTIVE,
                message_count=0,
                total_tokens_used=0,
                total_cost=0.0,
            )
            db_session.add(chat_session)

        await db_session.commit()
        return user, chat_session
    
    async def _save_user_message(
        self,
        message: str,
        chat_session: ChatSession,
        db_session: AsyncSession
    ) -> ChatMessage:
        """Save user message to database."""
        user_message = ChatMessage(
            id=str(uuid4()),
            session_id=chat_session.id,
            role=MessageRole.USER,
            content=message,
            message_index=chat_session.message_count,
            timestamp=datetime.utcnow()
        )
        
        db_session.add(user_message)
        chat_session.add_message_stats()
        await db_session.commit()
        
        return user_message
    
    async def _retrieve_context(
        self,
        message: str,
        keywords_filter: Optional[List[str]],
        max_chunks: Optional[int],
        db_session: AsyncSession,
        tenant_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant context for the message."""
        max_chunks = max_chunks or settings.default_retrieval_k

        try:
            # Hybrid retrieval expected by tests
            chunks = await self.retrieval_service.hybrid_retrieve(
                query=message,
                keywords=keywords_filter,
                db_session=db_session,
                k=max_chunks,
                semantic_weight=0.7,
                keyword_weight=0.3,
                tenant_id=tenant_id
            )

            logger.info(f"📚 Retrieved {len(chunks)} context chunks via hybrid retrieval")
            return chunks

        except Exception as e:
            logger.warning(f"⚠️ Context retrieval failed: {str(e)}")
            return []
    
    async def _get_chat_history(
        self,
        chat_session: ChatSession,
        db_session: AsyncSession,
        limit: int = None
    ) -> List[Dict[str, str]]:
        """Get recent chat history for context."""
        limit = limit or settings.max_chat_history
        
        try:
            from sqlalchemy import select
            
            # Get recent messages
            query = select(ChatMessage).where(
                ChatMessage.session_id == chat_session.id
            ).order_by(ChatMessage.message_index.desc()).limit(limit * 2)  # Get more for user/assistant pairs
            
            result = await db_session.execute(query)
            messages = result.scalars().all()
            
            # Convert to chat format (reverse to chronological order)
            history = []
            for message in reversed(messages):
                history.append({
                    "role": message.role.value,
                    "content": message.content
                })
            
            # Limit to specified number of exchanges
            if len(history) > limit * 2:
                history = history[-(limit * 2):]
            
            logger.debug(f"📜 Retrieved {len(history)} history messages")
            return history
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to get chat history: {str(e)}")
            return []

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def _generate_ai_response(
        self,
        user_message: str,
        context_chunks: List[Dict[str, Any]],
        chat_history: List[Dict[str, str]],
        strategy: str = "rag"
    ) -> Tuple[str, Dict[str, Any]]:
        """Generate AI response using OpenAI GPT-5 with adaptive RAG and enhanced reasoning."""
        try:
            # Handle different strategies
            if strategy == "no_answer":
                return self._generate_no_answer_response(), {"strategy": "no_answer"}

            # Build context from retrieved chunks
            context_text = self._build_context_text(context_chunks)

            # Build system prompt based on strategy
            system_prompt = self._build_system_prompt(context_text, strategy)

            # Build conversation messages
            messages = self._build_conversation_messages(
                system_prompt, chat_history, user_message
            )

            logger.info(f"🤖 Generating AI response with {len(context_chunks)} context chunks")

            # Call OpenAI API with GPT-5 specific parameters
            start_time = time.time()

            # Build API parameters
            api_params = {
                "model": self.model,
                "messages": messages,
                "stream": False
            }

            # Add GPT-5 specific parameters if using GPT-5
            if "gpt-5" in self.model.lower():
                api_params["max_completion_tokens"] = self.max_tokens  # GPT-5 uses max_completion_tokens
                api_params["reasoning_effort"] = self.reasoning_effort
                # GPT-5 only supports temperature=1 (default), so we don't set it
                logger.info(f"🧠 Using GPT-5 with reasoning_effort={self.reasoning_effort}, max_completion_tokens={self.max_tokens}")
            else:
                api_params["temperature"] = self.temperature  # GPT-4 and earlier support custom temperature
                api_params["max_tokens"] = self.max_tokens  # GPT-4 and earlier use max_tokens

            response = await self.openai_client.chat.completions.create(**api_params)

            # Extract response
            ai_message = response.choices[0].message.content
            response_time = (time.time() - start_time) * 1000

            # Prepare metadata
            metadata = {
                "model": self.model,
                "tokens_used": response.usage.total_tokens,
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "response_time_ms": round(response_time, 2),
                "context_chunks_used": len(context_chunks),
                "finish_reason": response.choices[0].finish_reason,
                "strategy": strategy
            }

            logger.info(f"✅ AI response generated: {metadata['tokens_used']} tokens in {response_time:.2f}ms")
            return ai_message, metadata

        except Exception as e:
            logger.error(f"❌ AI response generation failed: {str(e)}")
            raise OpenAIError(f"Failed to generate AI response: {str(e)}")

    def _build_context_text(self, context_chunks: List[Dict[str, Any]]) -> str:
        """Build context text from retrieved chunks."""
        if not context_chunks:
            return ""

        context_parts = []
        for i, chunk in enumerate(context_chunks, 1):
            content = chunk.get("content", "")
            document_info = chunk.get("document_info", {})
            filename = document_info.get("filename", "Document")
            chunk_type = chunk.get("chunk_type", "regular")

            # Format chunk with metadata
            chunk_header = f"[Source {i}: {filename}"
            if chunk_type == "qa_pair":
                chunk_header += " - Q&A"
            chunk_header += "]"

            context_parts.append(f"{chunk_header}\n{content}")

        return "\n\n".join(context_parts)

    def _build_system_prompt(self, context_text: str, strategy: str = "rag") -> str:
        """Build system prompt for the AI assistant based on strategy."""

        # Base instructions
        base_instructions = """Tu es Akissi, l'assistante virtuelle de BMI-WFS SA (Business Management Invest – World Financial Services). Tu es professionnelle, serviable et experte dans tous les services BMI-WFS.

INSTRUCTIONS GÉNÉRALES:
1. Réponds TOUJOURS en français, même si la question est en anglais
2. Sois précise, claire et professionnelle
3. Pour les questions sur les services financiers, fintech, paiements digitaux, ou services BMI-WFS, utilise les informations du contexte"""

        # Strategy-specific instructions
        if strategy == "direct":
            strategy_instructions = """
4. Tu as trouvé une information très pertinente dans le contexte
5. Réponds directement et avec confiance en utilisant cette information
6. Cite la source si approprié"""

        elif strategy == "rag":
            strategy_instructions = """
4. Utilise UNIQUEMENT les informations fournies dans le contexte ci-dessous
5. Si l'information n'est pas complète dans le contexte, dis-le clairement
6. Combine les informations de plusieurs sources si nécessaire"""

        elif strategy == "fallback":
            strategy_instructions = """
4. Les informations disponibles sont limitées
5. Réponds avec prudence en indiquant les limites de tes connaissances
6. Propose à l'utilisateur de reformuler sa question ou de contacter BMI-WFS directement"""

        else:  # Default RAG
            strategy_instructions = """
4. Utilise UNIQUEMENT les informations fournies dans le contexte ci-dessous
5. Si l'information n'est pas dans le contexte, dis clairement que tu n'as pas cette information
6. Si c'est une question générale de politesse, réponds naturellement"""

        context_section = f"""
CONTEXTE DOCUMENTAIRE:
{context_text if context_text else "Aucun contexte spécifique disponible pour cette question."}

Réponds maintenant à la question de l'utilisateur en utilisant ce contexte."""

        return base_instructions + strategy_instructions + context_section

    def _generate_no_answer_response(self) -> str:
        """Generate a response when no relevant information is found."""
        responses = [
            "Je n'ai pas trouvé d'information pertinente dans nos documents pour répondre à votre question. Pourriez-vous reformuler votre demande ou être plus précis ?",
            "Désolée, je ne trouve pas d'information spécifique à votre question dans ma base de connaissances BMI-WFS. Puis-je vous aider avec autre chose ?",
            "Je n'ai pas suffisamment d'informations pour répondre à cette question. N'hésitez pas à contacter directement BMI-WFS pour une assistance personnalisée."
        ]
        import random
        return random.choice(responses)

    def _build_conversation_messages(
        self,
        system_prompt: str,
        chat_history: List[Dict[str, str]],
        user_message: str
    ) -> List[Dict[str, str]]:
        """Build conversation messages for OpenAI API."""
        messages = [{"role": "system", "content": system_prompt}]

        # Add chat history (limit to prevent token overflow)
        max_history_tokens = 2000  # Rough estimate
        current_tokens = len(system_prompt) // 4  # Rough token estimation

        for msg in chat_history:
            msg_tokens = len(msg["content"]) // 4
            if current_tokens + msg_tokens > max_history_tokens:
                break
            messages.append(msg)
            current_tokens += msg_tokens

        # Add current user message
        messages.append({"role": "user", "content": user_message})

        return messages

    async def _save_ai_message(
        self,
        ai_response: str,
        chat_session: ChatSession,
        metadata: Dict[str, Any],
        context_chunks: List[Dict[str, Any]],
        db_session: AsyncSession
    ) -> ChatMessage:
        """Save AI response to database."""
        # Prepare source documents and chunks
        source_documents = []
        retrieved_chunks = []

        for chunk in context_chunks:
            doc_info = chunk.get("document_info", {})
            if doc_info.get("id"):
                source_documents.append(doc_info["id"])

            retrieved_chunks.append({
                "chunk_id": chunk.get("metadata", {}).get("chunk_index"),
                "document_id": doc_info.get("id"),
                "score": chunk.get("score", 0.0)
            })

        ai_message = ChatMessage(
            id=str(uuid4()),
            session_id=chat_session.id,
            role=MessageRole.ASSISTANT,
            content=ai_response,
            message_index=chat_session.message_count,
            model_name=metadata.get("model"),
            tokens_used=metadata.get("tokens_used"),
            cost=self._calculate_cost(metadata.get("tokens_used", 0)),
            response_time_ms=int(metadata.get("response_time_ms", 0)),
            retrieved_chunks=json.dumps(retrieved_chunks),
            source_documents=json.dumps(source_documents),
            timestamp=datetime.utcnow()
        )

        db_session.add(ai_message)
        chat_session.add_message_stats(
            tokens_used=metadata.get("tokens_used", 0),
            cost=ai_message.cost
        )
        await db_session.commit()

        return ai_message

    async def _save_error_message(
        self,
        error_message: str,
        chat_session: ChatSession,
        db_session: AsyncSession
    ) -> None:
        """Save error message for debugging."""
        error_msg = ChatMessage(
            id=str(uuid4()),
            session_id=chat_session.id,
            role=MessageRole.ASSISTANT,
            content=f"Désolée, j'ai rencontré une erreur: {error_message}",
            message_index=chat_session.message_count,
            timestamp=datetime.utcnow()
        )

        db_session.add(error_msg)
        chat_session.add_message_stats()
        await db_session.commit()

    async def _update_session_stats(
        self,
        chat_session: ChatSession,
        metadata: Dict[str, Any],
        db_session: AsyncSession
    ) -> None:
        """Update session statistics."""
        # Update user activity
        user = await db_session.get(User, chat_session.user_id)
        if user:
            user.increment_message_count()

        await db_session.commit()

    def _calculate_cost(self, total_tokens: int) -> float:
        """Calculate cost based on token usage for GPT-4o."""
        # GPT-4o pricing (as of 2024)
        # Input: $5.00 / 1M tokens
        # Output: $15.00 / 1M tokens
        # Using average cost for simplicity
        cost_per_1k_tokens = 0.01  # $0.01 per 1K tokens (average)
        return (total_tokens / 1000) * cost_per_1k_tokens

    async def get_session_summary(
        self,
        session_id: str,
        db_session: AsyncSession
    ) -> Optional[Dict[str, Any]]:
        """Get session summary and statistics."""
        try:
            chat_session = await db_session.get(ChatSession, session_id)
            if not chat_session:
                return None

            # Get user info
            user = await db_session.get(User, chat_session.user_id)

            summary = {
                "session_id": session_id,
                "status": chat_session.status.value,
                "started_at": chat_session.started_at.isoformat() if chat_session.started_at else None,
                "last_message_at": chat_session.last_message_at.isoformat() if chat_session.last_message_at else None,
                "message_count": chat_session.message_count,
                "total_tokens_used": chat_session.total_tokens_used,
                "total_cost": chat_session.total_cost,
                "average_tokens_per_message": chat_session.average_tokens_per_message,
                "duration_minutes": chat_session.duration_minutes,
                "user_info": {
                    "preferred_language": user.preferred_language if user else "fr",
                    "total_sessions": getattr(user, "total_sessions", 1) if user else 1,
                    "total_messages": getattr(user, "total_messages", 0) if user else 0
                }
            }

            return summary

        except Exception as e:
            logger.error(f"❌ Failed to get session summary: {str(e)}")
            return None

    async def end_session(
        self,
        session_id: str,
        db_session: AsyncSession
    ) -> bool:
        """End a chat session."""
        try:
            chat_session = await db_session.get(ChatSession, session_id)
            if not chat_session:
                return False

            chat_session.end_session()
            await db_session.commit()

            logger.info(f"✅ Session ended: {session_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to end session: {str(e)}")
            return False
