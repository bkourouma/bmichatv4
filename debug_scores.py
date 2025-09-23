#!/usr/bin/env python3
"""
Debug the scores returned by vector search.
"""

import asyncio
import sys
import os

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.services.vector_service import VectorService
from app.services.embedding_service import EmbeddingService

async def debug_scores():
    """Debug the scores returned by vector search."""
    
    print("🔍 Debugging vector search scores...")
    
    try:
        # Initialize services
        embedding_service = EmbeddingService()
        vector_service = VectorService()
        
        # Initialize vector service
        await vector_service.initialize()
        print("✅ Vector service initialized")
        
        # Test query
        query = "talk to me about ECA"
        print(f"📝 Query: '{query}'")
        
        # Generate embedding for the query
        query_embedding = await embedding_service.generate_embeddings([query])
        query_embedding = query_embedding[0]
        print(f"✅ Query embedding generated: {len(query_embedding)} dimensions")
        
        # Test hybrid search with tenant filter
        print("\n🔍 Testing hybrid search with tenant filter...")
        tenant_id = "a16f0313-4b24-4016-a75b-326207569a02"  # Imhotep Academy
        
        hybrid_results = await vector_service.hybrid_search(
            query_embedding=query_embedding,
            keywords=None,
            k=5,
            semantic_weight=0.7,
            keyword_weight=0.3,
            tenant_id=tenant_id
        )
        
        print(f"📊 Hybrid search returned: {type(hybrid_results)}")
        print(f"📊 Keys: {list(hybrid_results.keys()) if isinstance(hybrid_results, dict) else 'Not a dict'}")
        
        if isinstance(hybrid_results, dict) and "chunks" in hybrid_results:
            chunks = hybrid_results["chunks"]
            scores = hybrid_results.get("scores", [])
            distances = hybrid_results.get("distances", [])
            metadata = hybrid_results.get("metadata", [])
            
            print(f"📊 Found {len(chunks)} chunks")
            print(f"📊 Scores: {len(scores)} scores")
            print(f"📊 Distances: {len(distances)} distances")
            print(f"📊 Metadata: {len(metadata)} metadata entries")
            
            print("\n📊 Detailed results:")
            for i in range(min(len(chunks), 5)):
                chunk = chunks[i] if i < len(chunks) else "N/A"
                score = scores[i] if i < len(scores) else "N/A"
                distance = distances[i] if i < len(distances) else "N/A"
                meta = metadata[i] if i < len(metadata) else {}
                
                print(f"  {i+1}. Score: {score}")
                print(f"     Distance: {distance}")
                print(f"     Content: {chunk[:100] if isinstance(chunk, str) else chunk}...")
                print(f"     Metadata: {meta}")
                print(f"     Score >= 0.2? {score >= 0.2 if isinstance(score, (int, float)) else 'N/A'}")
                print()
        
    except Exception as e:
        print(f"❌ Error during score debugging: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_scores())
