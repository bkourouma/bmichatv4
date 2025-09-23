#!/usr/bin/env python3
"""
Debug chat service to understand why context_used is 0
"""

import asyncio
import sys
import os

# Add the app directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.chat_service import ChatService
from app.core.database import get_db

async def test_chat_service():
    print("🔍 Testing chat service directly...")
    
    # Test parameters (from the network request)
    message = "C'est quoi ExcoEca?"
    session_id = "chat_mfwe1ubh_qpdtoq"
    tenant_id = "3c3d400c-a1ce-4c38-a9c4-3c2bd0f7c963"
    max_context_chunks = 5
    
    print(f"📝 Message: {message}")
    print(f"🏢 Tenant ID: {tenant_id}")
    print(f"📊 Max context chunks: {max_context_chunks}")
    
    try:
        # Initialize chat service
        chat_service = ChatService()
        
        # Get database session
        async for db_session in get_db():
            print("\n🔄 Processing chat message...")
            
            # Call chat service with exact parameters from the network request
            response = await chat_service.process_chat_message(
                message=message,
                session_id=session_id,
                db_session=db_session,
                user_id=None,
                keywords_filter=None,
                use_history=True,
                max_context_chunks=max_context_chunks,
                tenant_id=tenant_id
            )
            
            print(f"\n📊 RESULTS:")
            print(f"✅ Response received: {type(response)}")
            print(f"📚 Context used: {response.get('context_used', 0)}")
            print(f"📄 Sources: {len(response.get('sources', []))}")
            print(f"💬 Message length: {len(response.get('message', ''))}")
            print(f"🔍 Message preview: {response.get('message', 'No message')[:200]}...")
            
            # Check sources details
            sources = response.get('sources', [])
            if sources:
                print(f"\n📄 Source details:")
                for i, source in enumerate(sources[:3]):
                    print(f"  {i+1}. Document ID: {source.get('document_id', 'N/A')}")
                    print(f"     Filename: {source.get('filename', 'N/A')}")
                    print(f"     Relevance: {source.get('relevance_score', 'N/A')}")
            else:
                print(f"\n❌ No sources found!")
            
            break  # Exit the async generator
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_chat_service())
