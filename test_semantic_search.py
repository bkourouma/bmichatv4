#!/usr/bin/env python3
"""
Test semantic search for ExcoEca queries
"""

import asyncio
import sys
import os

# Add the app directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.vector_service import VectorService
from app.services.embedding_service import EmbeddingService

async def test_search():
    print("🔍 Testing semantic search for ExcoEca queries...")
    
    # Initialize services
    vector_service = VectorService()
    embedding_service = EmbeddingService()

    await vector_service.initialize()
    # EmbeddingService doesn't need initialization
    
    # Test tenant ID (from database query)
    tenant_id = '3c3d400c-a1ce-4c38-a9c4-3c2bd0f7c963'
    
    # Test queries
    queries = [
        "C'est quoi ExcoEca?",
        "ExcoEca",
        "Cabinet Experts Comptables Associés",
        "ECA",
        "Kouamé Konan Alexandre"
    ]
    
    for query in queries:
        print(f"\n📝 Testing query: '{query}'")
        
        try:
            # Generate embedding for query
            query_embedding = await embedding_service.generate_single_embedding(query)
            print(f"   Generated embedding with {len(query_embedding)} dimensions")
            
            # Search in vector database
            results = await vector_service.search_similar_chunks(
                query_embedding=query_embedding,
                k=5,
                tenant_id=tenant_id
            )
            
            chunks = results.get('chunks', [])
            scores = results.get('scores', [])
            metadata = results.get('metadata', [])
            
            print(f"   Found {len(chunks)} chunks")
            
            if chunks:
                for i, (chunk, score, meta) in enumerate(zip(chunks[:2], scores[:2], metadata[:2])):
                    print(f"\n   Result {i+1}:")
                    print(f"     Score: {score:.4f}")
                    doc_id = meta.get('document_id', 'N/A')
                    print(f"     Document ID: {doc_id[:8]}...")
                    print(f"     Content: {chunk[:150]}...")
            else:
                print("   ❌ No chunks found!")
                
        except Exception as e:
            print(f"   ❌ Error during search: {e}")

if __name__ == "__main__":
    asyncio.run(test_search())
