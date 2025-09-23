#!/usr/bin/env python3
"""
Test the complete chat flow to debug the context retrieval issue.
"""

import asyncio
import sys
import os

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.services.chat_service import ChatService
from app.services.retrieval_service import RetrievalService
from app.services.vector_service import VectorService
from app.services.embedding_service import EmbeddingService
from app.core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession

async def test_chat_flow():
    """Test the complete chat flow."""
    
    print("🧪 Testing complete chat flow...")
    
    try:
        # Initialize services
        chat_service = ChatService()
        retrieval_service = RetrievalService()
        
        # Test parameters
        message = "talk to me about ECA"
        tenant_id = "a16f0313-4b24-4016-a75b-326207569a02"  # Imhotep Academy
        max_chunks = 5
        
        print(f"📝 Message: '{message}'")
        print(f"🏢 Tenant ID: {tenant_id}")
        print(f"📊 Max chunks: {max_chunks}")
        
        # Get database session
        async for db_session in get_db():
            print("\n1️⃣ Testing retrieval service directly...")
            
            # Test retrieval service directly
            chunks = await retrieval_service.hybrid_retrieve(
                query=message,
                keywords=None,
                db_session=db_session,
                k=max_chunks,
                semantic_weight=0.7,
                keyword_weight=0.3,
                tenant_id=tenant_id
            )
            
            print(f"📊 Retrieval service returned: {len(chunks)} chunks")
            for i, chunk in enumerate(chunks[:3]):
                print(f"  {i+1}. Type: {type(chunk)}")
                if isinstance(chunk, dict):
                    print(f"     Score: {chunk.get('score', 'N/A')}")
                    print(f"     Content: {chunk.get('content', 'N/A')[:100] if chunk.get('content') else 'N/A'}...")
                    print(f"     Document ID: {chunk.get('document_id', 'N/A')}")
                else:
                    print(f"     Chunk: {chunk}")
            
            print("\n2️⃣ Testing chat service context retrieval...")
            
            # Test chat service context retrieval
            context_chunks = await chat_service._retrieve_context(
                message=message,
                keywords_filter=None,
                db_session=db_session,
                max_chunks=max_chunks,
                tenant_id=tenant_id
            )
            
            print(f"📊 Chat service returned: {len(context_chunks)} context chunks")
            for i, chunk in enumerate(context_chunks[:3]):
                print(f"  {i+1}. Type: {type(chunk)}")
                if isinstance(chunk, dict):
                    print(f"     Score: {chunk.get('score', 'N/A')}")
                    print(f"     Content: {chunk.get('content', 'N/A')[:100] if chunk.get('content') else 'N/A'}...")
                    print(f"     Document ID: {chunk.get('document_id', 'N/A')}")
                else:
                    print(f"     Chunk: {chunk}")
            
            break  # Exit the async generator
        
    except Exception as e:
        print(f"❌ Error during chat flow test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_chat_flow())
