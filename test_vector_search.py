#!/usr/bin/env python3
"""
Test vector database search functionality.
"""

import asyncio
import sys
import os

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.services.vector_service import VectorService
from app.services.embedding_service import EmbeddingService

async def test_vector_search():
    """Test vector database search functionality."""
    
    print("🔍 Testing vector database search...")
    
    try:
        # Initialize services
        embedding_service = EmbeddingService()
        vector_service = VectorService()
        
        # Initialize vector service
        await vector_service.initialize()
        print("✅ Vector service initialized")
        
        # Test query
        query = "ECA"
        print(f"📝 Query: '{query}'")
        
        # Generate embedding for the query
        query_embedding = await embedding_service.generate_embeddings([query])
        query_embedding = query_embedding[0]  # Get the first (and only) embedding
        print(f"✅ Query embedding generated: {len(query_embedding)} dimensions")
        
        # Test search without tenant filter
        print("\n1️⃣ Testing search WITHOUT tenant filter...")
        results = await vector_service.search_similar_chunks(
            query_embedding=query_embedding,
            k=5,
            boost_qa_pairs=True
        )
        print(f"📊 Results found: {len(results)}")
        print(f"📊 Results type: {type(results)}")
        if isinstance(results, dict):
            print(f"📊 Results keys: {list(results.keys())}")
        elif isinstance(results, list) and len(results) > 0:
            for i, result in enumerate(results[:3]):
                print(f"  {i+1}. Result type: {type(result)}")
                if isinstance(result, dict):
                    print(f"     Score: {result.get('score', 'N/A')}")
                    print(f"     Content: {result.get('content', 'N/A')[:100] if result.get('content') else 'N/A'}...")
                    print(f"     Metadata: {result.get('metadata', {})}")
                else:
                    print(f"     Result: {result}")
        else:
            print("📊 No results or unexpected format")
        
        # Test search with tenant filter
        print("\n2️⃣ Testing search WITH tenant filter...")
        tenant_id = "a16f0313-4b24-4016-a75b-326207569a02"  # Imhotep Academy
        results_with_tenant = await vector_service.search_similar_chunks(
            query_embedding=query_embedding,
            k=5,
            boost_qa_pairs=True,
            tenant_id=tenant_id
        )
        print(f"📊 Results found with tenant filter: {len(results_with_tenant)}")
        if isinstance(results_with_tenant, list) and len(results_with_tenant) > 0:
            for i, result in enumerate(results_with_tenant[:3]):
                print(f"  {i+1}. Result type: {type(result)}")
                if isinstance(result, dict):
                    print(f"     Score: {result.get('score', 'N/A')}")
                    print(f"     Content: {result.get('content', 'N/A')[:100] if result.get('content') else 'N/A'}...")
                    print(f"     Metadata: {result.get('metadata', {})}")
                else:
                    print(f"     Result: {result}")
        else:
            print("📊 No results with tenant filter")
        
        # Test hybrid search
        print("\n3️⃣ Testing hybrid search...")
        hybrid_results = await vector_service.hybrid_search(
            query_embedding=query_embedding,
            keywords=["ECA", "Exco"],
            k=5,
            semantic_weight=0.7,
            keyword_weight=0.3,
            tenant_id=tenant_id
        )
        print(f"📊 Hybrid search results: {len(hybrid_results)}")
        if isinstance(hybrid_results, list) and len(hybrid_results) > 0:
            for i, result in enumerate(hybrid_results[:3]):
                print(f"  {i+1}. Result type: {type(result)}")
                if isinstance(result, dict):
                    print(f"     Score: {result.get('score', 'N/A')}")
                    print(f"     Content: {result.get('content', 'N/A')[:100] if result.get('content') else 'N/A'}...")
                    print(f"     Metadata: {result.get('metadata', {})}")
                else:
                    print(f"     Result: {result}")
        else:
            print("📊 No hybrid search results")
        
        # Check collection stats
        print("\n4️⃣ Checking collection statistics...")
        try:
            stats = await vector_service.get_collection_stats()
            print(f"📊 Collection stats: {stats}")
        except Exception as e:
            print(f"❌ Failed to get collection stats: {e}")
        
    except Exception as e:
        print(f"❌ Error during vector search test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_vector_search())
