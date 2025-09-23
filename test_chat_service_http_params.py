#!/usr/bin/env python3
"""
Test chat service with the exact same parameters that HTTP endpoint would use.
"""

import asyncio
import sys
import os

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.services.chat_service import ChatService
from app.core.database import get_db

async def test_chat_service_http_params():
    """Test chat service with HTTP endpoint parameters."""
    
    print("🧪 Testing chat service with HTTP endpoint parameters...")
    
    try:
        # Initialize chat service
        chat_service = ChatService()
        
        # Test parameters (exactly as HTTP endpoint would pass them)
        message = "talk to me about ECA"
        session_id = "test_http_params_123"
        user_id = None
        keywords_filter = None
        use_history = True
        max_context_chunks = None  # Default value from HTTP endpoint
        tenant_id = "a16f0313-4b24-4016-a75b-326207569a02"  # From request body
        
        print(f"📝 Message: '{message}'")
        print(f"📊 Session ID: {session_id}")
        print(f"👤 User ID: {user_id}")
        print(f"🔍 Keywords filter: {keywords_filter}")
        print(f"📚 Use history: {use_history}")
        print(f"📊 Max context chunks: {max_context_chunks}")
        print(f"🏢 Tenant ID: {tenant_id}")
        
        # Get database session
        async for db_session in get_db():
            print("\n🔄 Processing chat message (HTTP endpoint simulation)...")
            
            # Call chat service with exact HTTP endpoint parameters
            response = await chat_service.process_chat_message(
                message=message,
                session_id=session_id,
                db_session=db_session,
                user_id=user_id,
                keywords_filter=keywords_filter,
                use_history=use_history,
                max_context_chunks=max_context_chunks,
                tenant_id=tenant_id
            )
            
            print(f"\n📊 RESULTS:")
            print(f"✅ Response received: {type(response)}")
            print(f"📚 Context used: {response.get('context_used', 0)}")
            print(f"📄 Sources: {len(response.get('sources', []))}")
            print(f"💬 Message length: {len(response.get('message', ''))}")
            print(f"🔍 Message preview: {response.get('message', 'No message')[:200]}...")
            
            if response.get('context_used', 0) > 0:
                print("\n🎉 SUCCESS! Chat service working with HTTP params!")
                print(f"📊 Context chunks: {response.get('context_used')}")
                print(f"📚 Sources found: {len(response.get('sources', []))}")
                
                # Show source details
                sources = response.get('sources', [])
                for i, source in enumerate(sources[:3]):
                    print(f"  📄 Source {i+1}: {source.get('filename', 'Unknown')} (score: {source.get('score', 'N/A')})")
            else:
                print("\n❌ ISSUE: Chat service not working with HTTP params")
                print("This suggests the issue is in the HTTP request processing")
            
            break  # Exit the async generator
        
    except Exception as e:
        print(f"❌ Error during HTTP params test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_chat_service_http_params())
