#!/usr/bin/env python3
"""
Debug script to test retrieval functionality
"""

import asyncio
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

from app.core.database import get_db
from app.services.vector_service import VectorService
from app.services.retrieval_service import RetrievalService
from app.services.embedding_service import EmbeddingService
from app.models import Document, Tenant
from sqlalchemy import select
from loguru import logger

async def debug_retrieval():
    """Debug the retrieval process"""
    logger.info("🔍 Starting retrieval debug...")
    
    # Initialize services
    vector_service = VectorService()
    retrieval_service = RetrievalService()
    embedding_service = EmbeddingService()
    
    await vector_service.initialize()
    
    # Find Exco tenant
    async for db in get_db():
        try:
            # Get Exco tenant
            result = await db.execute(
                select(Tenant).where(Tenant.name.ilike('%exco%'))
            )
            tenant = result.scalar_one_or_none()
            
            if not tenant:
                logger.error("❌ Exco tenant not found")
                return
            
            logger.info(f"✅ Found tenant: {tenant.name} (ID: {tenant.id})")
            
            # Get documents for this tenant
            result = await db.execute(
                select(Document).where(Document.tenant_id == tenant.id)
            )
            documents = result.scalars().all()
            
            logger.info(f"📄 Found {len(documents)} documents for tenant")
            
            for doc in documents:
                logger.info(f"  - {doc.original_filename} (Status: {doc.status}, Chunks: {doc.chunk_count})")
            
            if not documents:
                logger.error("❌ No documents found for tenant")
                return
            
            # Test vector database directly
            logger.info("\n🔍 Testing vector database directly...")
            
            # Get tenant collection
            collection = await vector_service.get_tenant_collection(tenant.id)
            
            # Check collection contents
            all_results = collection.get()
            logger.info(f"📊 Total items in collection: {len(all_results['ids']) if all_results['ids'] else 0}")
            
            if all_results['ids']:
                # Show first few items
                for i in range(min(3, len(all_results['ids']))):
                    logger.info(f"  Item {i}: {all_results['documents'][i][:100]}...")
            
            # Test embedding generation
            logger.info("\n🧠 Testing embedding generation...")
            test_query = "Quand a été fondé Exco ECA et où est-il basé?"
            
            query_embedding = await embedding_service.generate_single_embedding(test_query)
            logger.info(f"✅ Generated query embedding: {len(query_embedding)} dimensions")
            
            # Test vector search directly
            logger.info("\n🔍 Testing vector search directly...")
            
            search_results = collection.query(
                query_embeddings=[query_embedding],
                n_results=5
            )
            
            logger.info(f"📊 Direct search results: {len(search_results['ids'][0]) if search_results['ids'] else 0}")
            
            if search_results['ids'] and search_results['ids'][0]:
                for i, (doc_id, distance) in enumerate(zip(search_results['ids'][0], search_results['distances'][0])):
                    content = search_results['documents'][0][i]
                    logger.info(f"  Result {i+1}: Distance={distance:.4f}, Content: {content[:100]}...")
            
            # Test retrieval service
            logger.info("\n🔍 Testing retrieval service...")
            
            chunks = await retrieval_service.retrieve_relevant_chunks(
                query=test_query,
                db_session=db,
                k=5,
                tenant_id=tenant.id
            )
            
            logger.info(f"📊 Retrieval service results: {len(chunks)}")
            
            for i, chunk in enumerate(chunks):
                logger.info(f"  Chunk {i+1}: Score={chunk.get('score', 'N/A')}, Content: {chunk.get('content', '')[:100]}...")
            
            # Test hybrid retrieval
            logger.info("\n🔍 Testing hybrid retrieval...")
            
            hybrid_chunks = await retrieval_service.hybrid_retrieve(
                query=test_query,
                keywords=None,
                db_session=db,
                k=5,
                tenant_id=tenant.id
            )
            
            logger.info(f"📊 Hybrid retrieval results: {len(hybrid_chunks)}")
            
            for i, chunk in enumerate(hybrid_chunks):
                logger.info(f"  Hybrid {i+1}: Score={chunk.get('score', 'N/A')}, Content: {chunk.get('content', '')[:100]}...")
            
            await db.close()
            
        except Exception as e:
            logger.error(f"❌ Error in debug: {e}")
            await db.close()
            raise
        break

if __name__ == "__main__":
    asyncio.run(debug_retrieval())
