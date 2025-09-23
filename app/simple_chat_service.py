"""
Simplified chat service using PostgreSQL + pgvector
"""

import openai
import time
import uuid
from typing import List, Dict, Any, Optional
from loguru import logger
import os
import re

from app.simple_database import db

class SimpleChatService:
    def __init__(self):
        self.openai_client = openai.AsyncOpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text using OpenAI"""
        try:
            response = await self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"❌ Error generating embedding: {e}")
            raise
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        try:
            response = await self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=texts
            )
            return [item.embedding for item in response.data]
        except Exception as e:
            logger.error(f"❌ Error generating embeddings: {e}")
            raise
    
    def split_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into overlapping chunks"""
        # Clean text
        text = re.sub(r'\s+', ' ', text.strip())
        
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence endings
                sentence_end = text.rfind('.', start, end)
                if sentence_end > start + chunk_size // 2:
                    end = sentence_end + 1
                else:
                    # Look for word boundary
                    word_end = text.rfind(' ', start, end)
                    if word_end > start + chunk_size // 2:
                        end = word_end
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
            if start >= len(text):
                break
        
        return chunks
    
    async def process_document(
        self, 
        tenant_id: str, 
        filename: str, 
        original_filename: str, 
        content: str, 
        file_size: int
    ) -> str:
        """Process a document: store it and create embeddings"""
        start_time = time.time()
        
        try:
            # 1. Create document record
            document_id = await db.create_document(
                tenant_id, filename, original_filename, content, file_size
            )
            
            # 2. Split into chunks
            chunks = self.split_text(content)
            logger.info(f"📄 Split document into {len(chunks)} chunks")
            
            # 3. Generate embeddings
            embeddings = await self.generate_embeddings(chunks)
            logger.info(f"🧠 Generated {len(embeddings)} embeddings")
            
            # 4. Store chunks with embeddings
            await db.store_chunks_with_embeddings(
                tenant_id, document_id, chunks, embeddings
            )
            
            processing_time = time.time() - start_time
            logger.info(f"✅ Document processed in {processing_time:.2f}s")
            
            return document_id
            
        except Exception as e:
            logger.error(f"❌ Error processing document: {e}")
            raise
    
    async def chat(
        self, 
        tenant_id: str, 
        message: str, 
        session_id: str = None,
        use_history: bool = True,
        max_context_chunks: int = 5
    ) -> Dict[str, Any]:
        """Handle a chat message"""
        start_time = time.time()
        
        try:
            # Generate session ID if not provided
            if not session_id:
                session_id = str(uuid.uuid4())
            
            # Get or create chat session
            session_db_id = await db.get_or_create_chat_session(tenant_id, session_id)
            
            # Save user message
            await db.save_chat_message(session_db_id, "user", message)
            
            # Generate embedding for user message
            query_embedding = await self.generate_embedding(message)
            
            # Search for relevant chunks
            relevant_chunks = await db.search_similar_chunks(
                tenant_id, query_embedding, max_context_chunks
            )
            
            logger.info(f"🔍 Found {len(relevant_chunks)} relevant chunks")
            
            # Get chat history if requested
            history = []
            if use_history:
                history = await db.get_chat_history(session_db_id, limit=6)
            
            # Generate AI response
            ai_response = await self._generate_ai_response(
                message, relevant_chunks, history
            )
            
            # Save AI response
            await db.save_chat_message(session_db_id, "assistant", ai_response)
            
            response_time = time.time() - start_time
            
            return {
                "message": ai_response,
                "session_id": session_id,
                "message_id": str(uuid.uuid4()),
                "sources": [
                    {
                        "filename": chunk["filename"],
                        "content": chunk["content"][:200] + "...",
                        "relevance_score": chunk["similarity_score"]
                    }
                    for chunk in relevant_chunks
                ],
                "context_used": len(relevant_chunks),
                "response_time_ms": round(response_time * 1000, 2),
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")
            }
            
        except Exception as e:
            logger.error(f"❌ Error in chat: {e}")
            raise
    
    async def _generate_ai_response(
        self, 
        user_message: str, 
        relevant_chunks: List[Dict[str, Any]], 
        history: List[Dict[str, Any]]
    ) -> str:
        """Generate AI response using OpenAI"""
        
        # Build context from relevant chunks
        context = ""
        if relevant_chunks:
            context = "\n\n".join([
                f"Document: {chunk['filename']}\nContent: {chunk['content']}"
                for chunk in relevant_chunks
            ])
        
        # Build conversation history
        messages = [
            {
                "role": "system",
                "content": f"""Tu es un assistant IA spécialisé pour BMI (Business Management Intelligence). 
Tu réponds en français et tu es expert en audit, expertise comptable, et conseil aux entreprises.

Contexte disponible:
{context if context else "Aucun contexte spécifique disponible."}

Instructions:
- Réponds en français
- Utilise le contexte fourni pour donner des réponses précises
- Si tu ne trouves pas d'information dans le contexte, dis-le clairement
- Sois professionnel et utile"""
            }
        ]
        
        # Add conversation history
        for msg in history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Add current user message
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        try:
            response = await self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                max_tokens=1000,
                temperature=0.7
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"❌ Error generating AI response: {e}")
            return "Désolé, je rencontre une erreur technique. Veuillez réessayer."

# Global chat service instance
chat_service = SimpleChatService()
