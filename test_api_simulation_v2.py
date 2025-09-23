#!/usr/bin/env python3
"""
Simulate the exact API endpoint logic to debug the context retrieval issue.
"""

import asyncio
import json
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.routers.chat import ChatRequest, chat_service
from app.models import Tenant

async def test_api_simulation():
    """Simulate the exact API endpoint logic."""
    
    print("🔍 Simulating API endpoint logic...")
    
    # Create a ChatRequest object exactly like the API would
    request = ChatRequest(
        message="talk to me about ECA",
        tenant_id="a16f0313-4b24-4016-a75b-326207569a02",
        use_history=True,
        max_context_chunks=5
    )
    
    print(f"📝 Request object:")
    print(f"   message: {request.message}")
    print(f"   tenant_id: {request.tenant_id}")
    print(f"   use_history: {request.use_history}")
    print(f"   max_context_chunks: {request.max_context_chunks}")
    
    # Simulate the API endpoint logic
    session_id = request.session_id or str(uuid4())
    tenant_id = request.tenant_id  # No tenant from auth, use request body
    
    print(f"\n🔧 API Logic Simulation:")
    print(f"   session_id: {session_id}")
    print(f"   tenant_id: {tenant_id}")
    print(f"   tenant from auth: None (simulating no auth)")
    
    # Get database session
    async for db in get_db():
        try:
            print(f"\n📤 Calling chat_service.process_chat_message...")
            print(f"   Parameters:")
            print(f"     message: {request.message}")
            print(f"     session_id: {session_id}")
            print(f"     tenant_id: {tenant_id}")
            print(f"     use_history: {request.use_history or True}")
            print(f"     max_context_chunks: {request.max_context_chunks}")
            
            # Call the chat service exactly like the API does
            response_data = await chat_service.process_chat_message(
                message=request.message,
                session_id=session_id,
                db_session=db,
                user_id=request.user_id,
                keywords_filter=request.keywords,
                use_history=request.use_history or True,
                max_context_chunks=request.max_context_chunks,
                tenant_id=tenant_id
            )
            
            print(f"\n📥 Response from chat service:")
            print(f"   message length: {len(response_data.get('message', ''))}")
            print(f"   context_used: {response_data.get('context_used', 0)}")
            print(f"   sources count: {len(response_data.get('sources', []))}")
            print(f"   tokens_used: {response_data.get('tokens_used', 0)}")
            
            if response_data.get('sources'):
                print(f"\n📄 Sources:")
                for i, source in enumerate(response_data['sources']):
                    print(f"   {i+1}. {source.get('filename', 'Unknown')} (score: {source.get('relevance_score', 'N/A')})")
            
            if response_data.get('context_used', 0) > 0:
                print("\n🎉 SUCCESS! Context retrieved in API simulation!")
            else:
                print("\n❌ No context retrieved in API simulation")
                
            break
            
        except Exception as e:
            print(f"\n❌ Exception: {e}")
            import traceback
            traceback.print_exc()
            break

if __name__ == "__main__":
    asyncio.run(test_api_simulation())
