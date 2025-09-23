#!/usr/bin/env python3
"""
Test the FINAL BYPASS directly.
"""

import asyncio
import sys
import os

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.services.retrieval_service import RetrievalService
from app.core.database import get_db

async def test_bypass_direct():
    """Test the FINAL BYPASS directly."""
    
    print("🧪 Testing FINAL BYPASS directly...")
    
    try:
        # Initialize retrieval service
        retrieval_service = RetrievalService()
        
        # Test parameters
        query = "talk to me about ECA"
        tenant_id = "a16f0313-4b24-4016-a75b-326207569a02"  # Imhotep Academy
        
        print(f"📝 Query: '{query}'")
        print(f"🏢 Tenant ID: {tenant_id}")
        
        # Get database session
        async for db_session in get_db():
            print("\n🔄 Testing hybrid retrieval with FINAL BYPASS...")
            
            # Call hybrid retrieval directly
            chunks = await retrieval_service.hybrid_retrieve(
                query=query,
                keywords=None,
                db_session=db_session,
                k=5,
                semantic_weight=0.7,
                keyword_weight=0.3,
                tenant_id=tenant_id
            )
            
            print(f"\n📊 RESULTS:")
            print(f"✅ Chunks returned: {len(chunks)}")
            
            if len(chunks) > 0:
                print("\n🎉 SUCCESS! FINAL BYPASS is working!")
                for i, chunk in enumerate(chunks[:3]):
                    print(f"  📄 Chunk {i+1}:")
                    print(f"     Score: {chunk.get('score', 'N/A')}")
                    print(f"     Bypass used: {chunk.get('bypass_used', False)}")
                    print(f"     Content: {chunk.get('content', 'N/A')[:100]}...")
                    print(f"     Document ID: {chunk.get('document_id', 'N/A')}")
                    print()
            else:
                print("\n❌ FINAL BYPASS not working - no chunks returned")
            
            break  # Exit the async generator
        
    except Exception as e:
        print(f"❌ Error during bypass test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_bypass_direct())
