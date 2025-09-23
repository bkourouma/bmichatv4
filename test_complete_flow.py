#!/usr/bin/env python3
"""
Test the complete chat flow exactly as the server would do it.
"""

import asyncio
import sys
import os

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.services.chat_service import ChatService
from app.core.database import get_db

async def test_complete_flow():
    """Test the complete chat flow exactly as the server would do it."""
    
    print("🧪 Testing complete chat flow (server simulation)...")
    
    try:
        # Initialize chat service (same as server)
        chat_service = ChatService()
        
        # Test parameters (same as the failing server test)
        message = "talk to me about ECA"
        tenant_id = "a16f0313-4b24-4016-a75b-326207569a02"  # Imhotep Academy
        session_id = "test_session_123"
        use_history = True
        max_context_chunks = 5
        
        print(f"📝 Message: '{message}'")
        print(f"🏢 Tenant ID: {tenant_id}")
        print(f"📊 Max chunks: {max_context_chunks}")
        print(f"📚 Use history: {use_history}")
        
        # Get database session (same as server)
        async for db_session in get_db():
            print("\n🔄 Processing chat message (same as server)...")
            
            # Call the exact same method the server calls
            response = await chat_service.process_chat_message(
                message=message,
                session_id=session_id,
                db_session=db_session,
                use_history=use_history,
                keywords_filter=None,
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
                print("\n🎉 SUCCESS! The fix is working - context is being retrieved!")
                print(f"📊 Context chunks: {response.get('context_used')}")
                print(f"📚 Sources found: {len(response.get('sources', []))}")
                
                # Show source details
                sources = response.get('sources', [])
                for i, source in enumerate(sources[:3]):
                    print(f"  Source {i+1}: {source.get('filename', 'Unknown')} (score: {source.get('score', 'N/A')})")
            else:
                print("\n❌ ISSUE: Still no context being retrieved")
                print("This suggests there might be another issue in the processing pipeline")
            
            break  # Exit the async generator
        
    except Exception as e:
        print(f"❌ Error during complete flow test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_complete_flow())
