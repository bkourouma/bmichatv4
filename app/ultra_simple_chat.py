#!/usr/bin/env python3
"""
Ultra-simple chat implementation using SQLite + in-memory vector search
This eliminates all the complexity and just works!
"""

import sqlite3
import openai
import json
import time
import uuid
import numpy as np
from typing import List, Dict, Any, Optional
from loguru import logger
import os
import re
import PyPDF2
import io
from pathlib import Path
from sklearn.metrics.pairwise import cosine_similarity
import pickle
import warnings
warnings.filterwarnings("ignore")

class UltraSimpleChat:
    def __init__(self):
        self.db_path = "data/simple_chat.db"
        self.embeddings_path = "data/embeddings.pkl"
        self.openai_client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Ensure data directory exists
        Path("data").mkdir(exist_ok=True)
        
        # Initialize database
        self.init_database()
        
        # Load embeddings cache
        self.embeddings_cache = self.load_embeddings_cache()
    
    def init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tenants (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                api_key TEXT UNIQUE NOT NULL
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                tenant_id TEXT,
                filename TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (tenant_id) REFERENCES tenants (id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id TEXT PRIMARY KEY,
                tenant_id TEXT,
                document_id TEXT,
                chunk_index INTEGER,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (tenant_id) REFERENCES tenants (id),
                FOREIGN KEY (document_id) REFERENCES documents (id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id TEXT PRIMARY KEY,
                tenant_id TEXT,
                session_id TEXT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (tenant_id) REFERENCES tenants (id)
            )
        """)
        
        # Insert demo tenants if not exists
        demo_tenants = [
            ("exco-eca-tenant", "Exco ECA", "bmi_exco_simple_key_123"),
            ("imhotep-tenant", "Imhotep Academy", "bmi_imhotep_simple_key_456"),
            ("admin-tenant", "System Admin", "bmi_admin_simple_key_789"),
        ]

        for tenant_id, tenant_name, api_key in demo_tenants:
            cursor.execute("""
                INSERT OR IGNORE INTO tenants (id, name, api_key)
                VALUES (?, ?, ?)
            """, (tenant_id, tenant_name, api_key))
        
        conn.commit()
        conn.close()
        logger.info("✅ Database initialized")
    
    def load_embeddings_cache(self) -> Dict[str, np.ndarray]:
        """Load embeddings cache from disk"""
        if os.path.exists(self.embeddings_path):
            try:
                with open(self.embeddings_path, 'rb') as f:
                    cache = pickle.load(f)
                logger.info(f"✅ Loaded {len(cache)} embeddings from cache")
                return cache
            except Exception as e:
                logger.warning(f"⚠️ Failed to load embeddings cache: {e}")
        
        return {}
    
    def save_embeddings_cache(self):
        """Save embeddings cache to disk"""
        try:
            with open(self.embeddings_path, 'wb') as f:
                pickle.dump(self.embeddings_cache, f)
            logger.info(f"✅ Saved {len(self.embeddings_cache)} embeddings to cache")
        except Exception as e:
            logger.error(f"❌ Failed to save embeddings cache: {e}")
    
    def get_tenant_by_api_key(self, api_key: str) -> Optional[Dict[str, str]]:
        """Get tenant by API key"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, name FROM tenants WHERE api_key = ?", (api_key,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {"id": row[0], "name": row[1]}
        return None
    
    def generate_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for text"""
        # Check cache first
        if text in self.embeddings_cache:
            return self.embeddings_cache[text]
        
        try:
            response = self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            embedding = np.array(response.data[0].embedding)
            
            # Cache the embedding
            self.embeddings_cache[text] = embedding
            
            return embedding
        except Exception as e:
            logger.error(f"❌ Error generating embedding: {e}")
            # Return a zero vector as fallback
            return np.zeros(1536)
    
    def split_text(self, text: str, chunk_size: int = 1000) -> List[str]:
        """Split text into chunks"""
        # Clean text
        text = re.sub(r'\s+', ' ', text.strip())
        
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        words = text.split()
        current_chunk = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 > chunk_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = [word]
                current_length = len(word)
            else:
                current_chunk.append(word)
                current_length += len(word) + 1
        
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks
    
    def extract_pdf_text(self, pdf_content: bytes) -> str:
        """Extract text from PDF"""
        try:
            pdf_file = io.BytesIO(pdf_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text.strip()
        except Exception as e:
            logger.error(f"❌ PDF extraction error: {e}")
            raise
    
    def upload_document(self, tenant_id: str, filename: str, content: str) -> str:
        """Upload and process a document"""
        document_id = str(uuid.uuid4())
        
        # Store document
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO documents (id, tenant_id, filename, content)
            VALUES (?, ?, ?, ?)
        """, (document_id, tenant_id, filename, content))
        
        # Split into chunks and store
        chunks = self.split_text(content)
        
        for i, chunk in enumerate(chunks):
            chunk_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO document_chunks (id, tenant_id, document_id, chunk_index, content)
                VALUES (?, ?, ?, ?, ?)
            """, (chunk_id, tenant_id, document_id, i, chunk))
            
            # Generate and cache embedding
            self.generate_embedding(chunk)
        
        conn.commit()
        conn.close()
        
        # Save embeddings cache
        self.save_embeddings_cache()
        
        logger.info(f"✅ Document uploaded: {filename} ({len(chunks)} chunks)")
        return document_id
    
    def search_similar_chunks(self, tenant_id: str, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search for similar chunks"""
        # Generate query embedding
        query_embedding = self.generate_embedding(query)
        
        # Get all chunks for tenant
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT dc.content, d.filename, dc.id
            FROM document_chunks dc
            JOIN documents d ON dc.document_id = d.id
            WHERE dc.tenant_id = ?
        """, (tenant_id,))
        
        chunks = cursor.fetchall()
        conn.close()
        
        if not chunks:
            return []
        
        # Calculate similarities
        similarities = []
        for content, filename, chunk_id in chunks:
            chunk_embedding = self.generate_embedding(content)
            similarity = cosine_similarity([query_embedding], [chunk_embedding])[0][0]
            
            similarities.append({
                "content": content,
                "filename": filename,
                "chunk_id": chunk_id,
                "similarity_score": float(similarity)
            })
        
        # Sort by similarity and return top results
        similarities.sort(key=lambda x: x["similarity_score"], reverse=True)
        return similarities[:limit]
    
    def chat(self, tenant_id: str, message: str, session_id: str = None) -> Dict[str, Any]:
        """Handle a chat message"""
        start_time = time.time()
        
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # Save user message
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO chat_messages (id, tenant_id, session_id, role, content)
            VALUES (?, ?, ?, ?, ?)
        """, (str(uuid.uuid4()), tenant_id, session_id, "user", message))
        
        conn.commit()
        conn.close()
        
        # Search for relevant chunks
        relevant_chunks = self.search_similar_chunks(tenant_id, message, limit=5)
        
        # Build context
        context = ""
        if relevant_chunks:
            context = "\n\n".join([
                f"Document: {chunk['filename']}\nContent: {chunk['content']}"
                for chunk in relevant_chunks
            ])
        
        # Generate AI response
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
            },
            {
                "role": "user",
                "content": message
            }
        ]
        
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                max_tokens=1000,
                temperature=0.7
            )
            
            ai_response = response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"❌ Error generating AI response: {e}")
            ai_response = "Désolé, je rencontre une erreur technique. Veuillez réessayer."
        
        # Save AI response
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO chat_messages (id, tenant_id, session_id, role, content)
            VALUES (?, ?, ?, ?, ?)
        """, (str(uuid.uuid4()), tenant_id, session_id, "assistant", ai_response))
        
        conn.commit()
        conn.close()
        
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

# Global instance
ultra_chat = UltraSimpleChat()
