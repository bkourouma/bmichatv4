"""
Simplified PostgreSQL database connection with pgvector support
"""

import asyncio
import asyncpg
from typing import List, Dict, Any, Optional
from loguru import logger
import os

class SimpleDatabase:
    def __init__(self):
        self.pool = None
        self.database_url = os.getenv(
            "DATABASE_URL",
            "postgresql://bmichat:bmichat123@localhost:5433/bmichat"
        )
    
    async def initialize(self):
        """Initialize database connection pool"""
        try:
            self.pool = await asyncpg.create_pool(
                self.database_url,
                min_size=1,
                max_size=10,
                command_timeout=60
            )
            logger.info("✅ Database pool initialized")
            
            # Test connection
            async with self.pool.acquire() as conn:
                result = await conn.fetchval("SELECT 1")
                logger.info(f"✅ Database connection test: {result}")
                
        except Exception as e:
            logger.error(f"❌ Failed to initialize database: {e}")
            raise
    
    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("✅ Database pool closed")
    
    async def get_tenant_by_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """Get tenant by API key"""
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, name, slug, api_key, contact_email FROM tenants WHERE api_key = $1 AND is_active = true",
                api_key
            )
            return dict(row) if row else None
    
    async def create_document(self, tenant_id: str, filename: str, original_filename: str, content: str, file_size: int) -> str:
        """Create a new document"""
        async with self.pool.acquire() as conn:
            doc_id = await conn.fetchval(
                """
                INSERT INTO documents (tenant_id, filename, original_filename, content, file_size)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING id
                """,
                tenant_id, filename, original_filename, content, file_size
            )
            return str(doc_id)
    
    async def store_chunks_with_embeddings(
        self, 
        tenant_id: str, 
        document_id: str, 
        chunks: List[str], 
        embeddings: List[List[float]]
    ):
        """Store document chunks with their embeddings"""
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                # Insert chunks
                for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                    await conn.execute(
                        """
                        INSERT INTO document_chunks (tenant_id, document_id, chunk_index, content, embedding)
                        VALUES ($1, $2, $3, $4, $5)
                        """,
                        tenant_id, document_id, i, chunk, embedding
                    )
                
                # Update document chunk count
                await conn.execute(
                    "UPDATE documents SET chunk_count = $1 WHERE id = $2",
                    len(chunks), document_id
                )
                
                logger.info(f"✅ Stored {len(chunks)} chunks for document {document_id}")
    
    async def search_similar_chunks(
        self, 
        tenant_id: str, 
        query_embedding: List[float], 
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for similar chunks using vector similarity"""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT 
                    dc.content,
                    d.original_filename,
                    d.id as document_id,
                    1 - (dc.embedding <=> $2) as similarity_score
                FROM document_chunks dc
                JOIN documents d ON dc.document_id = d.id
                WHERE dc.tenant_id = $1
                ORDER BY dc.embedding <=> $2
                LIMIT $3
                """,
                tenant_id, query_embedding, limit
            )
            
            return [
                {
                    "content": row["content"],
                    "filename": row["original_filename"],
                    "document_id": str(row["document_id"]),
                    "similarity_score": float(row["similarity_score"])
                }
                for row in rows
            ]
    
    async def get_or_create_chat_session(self, tenant_id: str, session_id: str) -> str:
        """Get or create a chat session"""
        async with self.pool.acquire() as conn:
            # Try to get existing session
            existing = await conn.fetchval(
                "SELECT id FROM chat_sessions WHERE tenant_id = $1 AND session_id = $2",
                tenant_id, session_id
            )
            
            if existing:
                return str(existing)
            
            # Create new session
            new_id = await conn.fetchval(
                """
                INSERT INTO chat_sessions (tenant_id, session_id)
                VALUES ($1, $2)
                RETURNING id
                """,
                tenant_id, session_id
            )
            return str(new_id)
    
    async def save_chat_message(self, session_db_id: str, role: str, content: str):
        """Save a chat message"""
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO chat_messages (session_id, role, content)
                VALUES ($1, $2, $3)
                """,
                session_db_id, role, content
            )
    
    async def get_chat_history(self, session_db_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get chat history for a session"""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT role, content, created_at
                FROM chat_messages
                WHERE session_id = $1
                ORDER BY created_at DESC
                LIMIT $2
                """,
                session_db_id, limit
            )
            
            return [
                {
                    "role": row["role"],
                    "content": row["content"],
                    "timestamp": row["created_at"].isoformat()
                }
                for row in reversed(rows)  # Reverse to get chronological order
            ]

# Global database instance
db = SimpleDatabase()
