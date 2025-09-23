#!/usr/bin/env python3
"""
Debug tenant_id issue specifically.
"""

import asyncio
import json
from uuid import uuid4

from app.core.database import get_db
from app.services.chat_service import ChatService

async def test_tenant_id_debug():
    """Test tenant_id processing specifically."""
    
    print("🔍 Debugging tenant_id issue...")
    
    # Test with the exact tenant_id from the HTTP API
    tenant_id = "a16f0313-4b24-4016-a75b-326207569a02"
    session_id = str(uuid4())
    
    print(f"📝 Test parameters:")
    print(f"   tenant_id: {tenant_id}")
    print(f"   session_id: {session_id}")
    
    # Get database session
    async for db in get_db():
        try:
            chat_service = ChatService()
            
            print(f"\n📤 Calling chat_service.process_chat_message...")
            
            # Call the chat service with the exact same parameters as the HTTP API
            response_data = await chat_service.process_chat_message(
                message="talk to me about ECA",
                session_id=session_id,
                db_session=db,
                user_id=None,
                keywords_filter=None,
                use_history=True,
                max_context_chunks=5,
                tenant_id=tenant_id
            )
            
            print(f"\n📥 Response from chat service:")
            print(f"   message length: {len(response_data.get('message', ''))}")
            print(f"   context_used: {response_data.get('context_used', 0)}")
            print(f"   sources count: {len(response_data.get('sources', []))}")
            print(f"   tokens_used: {response_data.get('tokens_used', 0)}")
            
            # Check if the response contains the fallback message
            message = response_data.get('message', '')
            if 'Désolée' in message or 'je ne trouve pas' in message:
                print(f"\n❌ FALLBACK RESPONSE DETECTED!")
                print(f"   Message: {message[:100]}...")
            else:
                print(f"\n✅ SUCCESS! No fallback response detected.")
                print(f"   Message: {message[:100]}...")
            
            if response_data.get('sources'):
                print(f"\n📄 Sources:")
                for i, source in enumerate(response_data['sources']):
                    print(f"   {i+1}. {source.get('filename', 'Unknown')} (score: {source.get('relevance_score', 'N/A')})")
            
            if response_data.get('context_used', 0) > 0:
                print("\n🎉 SUCCESS! Context retrieved!")
            else:
                print("\n❌ No context retrieved")
                
            break
            
        except Exception as e:
            print(f"\n❌ Exception: {e}")
            import traceback
            traceback.print_exc()
            break

if __name__ == "__main__":
    asyncio.run(test_tenant_id_debug())
