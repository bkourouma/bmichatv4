#!/usr/bin/env python3
"""
Debug database session issue.
"""

import asyncio
import json
from uuid import uuid4

from app.core.database import get_db
from app.services.chat_service import ChatService
from app.services.retrieval_service import RetrievalService

async def test_db_session_debug():
    """Test database session issue."""
    
    print("🔍 Debugging database session issue...")
    
    # Test with the exact tenant_id from the HTTP API
    tenant_id = "a16f0313-4b24-4016-a75b-326207569a02"
    
    print(f"📝 Test parameters:")
    print(f"   tenant_id: {tenant_id}")
    
    # Get database session
    async for db in get_db():
        try:
            print(f"\n📤 Testing retrieval service directly...")
            
            # Test retrieval service directly
            retrieval_service = RetrievalService()
            
            chunks = await retrieval_service.hybrid_retrieve(
                query="talk to me about ECA",
                keywords=None,
                db_session=db,
                k=5,
                semantic_weight=0.7,
                keyword_weight=0.3,
                tenant_id=tenant_id
            )
            
            print(f"📥 Retrieval service result:")
            print(f"   chunks count: {len(chunks)}")
            
            if chunks:
                print(f"   first chunk content: {chunks[0].get('content', '')[:100]}...")
                print(f"   first chunk document: {chunks[0].get('document_info', {}).get('filename', 'Unknown')}")
            else:
                print(f"   ❌ No chunks retrieved!")
                
            break
            
        except Exception as e:
            print(f"\n❌ Exception: {e}")
            import traceback
            traceback.print_exc()
            break

if __name__ == "__main__":
    asyncio.run(test_db_session_debug())
