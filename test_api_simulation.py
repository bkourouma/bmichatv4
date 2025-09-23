#!/usr/bin/env python3
"""
Simulate the API endpoint exactly to see what's happening.
"""

import asyncio
import sys
import os
from uuid import uuid4

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.services.chat_service import ChatService
from app.core.database import get_db
from app.routers.chat import ChatRequest

async def simulate_api_endpoint():
    """Simulate exactly what the API endpoint does."""
    
    print("🧪 Simulating API endpoint...")
    
    # Create the same request object that the API would receive
    request = ChatRequest(
        message="talk to me about ECA",
        session_id=f"simulate_api_{uuid4().hex[:8]}",
        tenant_id="a16f0313-4b24-4016-a75b-326207569a02",
        use_history=True,
        max_context_chunks=5
    )
    
    print(f"📝 Request object created:")
    print(f"   message: {request.message}")
    print(f"   session_id: {request.session_id}")
    print(f"   tenant_id: {request.tenant_id}")
    print(f"   use_history: {request.use_history}")
    print(f"   max_context_chunks: {request.max_context_chunks}")
    
    # Simulate the API endpoint logic
    session_id = request.session_id or str(uuid4())
    tenant_id = None if None else request.tenant_id  # Simulate: tenant.id if tenant else request.tenant_id
    
    print(f"\n🔍 API endpoint logic:")
    print(f"   session_id: {session_id}")
    print(f"   tenant_id: {tenant_id}")
    
    try:
        # Initialize chat service
        chat_service = ChatService()
        
        async for db_session in get_db():
            # Process chat message using chat service (exactly like API endpoint)
            response_data = await chat_service.process_chat_message(
                message=request.message,
                session_id=session_id,
                db_session=db_session,
                user_id=request.user_id,
                keywords_filter=request.keywords,
                use_history=request.use_history or True,
                max_context_chunks=request.max_context_chunks,
                tenant_id=tenant_id
            )
            
            print(f"\n📊 Results:")
            print(f"   Context used: {response_data.get('context_used', 0)}")
            print(f"   Sources count: {len(response_data.get('sources', []))}")
            print(f"   Response time: {response_data.get('response_time_ms', 0)}ms")
            
            if response_data.get('context_used', 0) > 0:
                print("\n🎉 SUCCESS! API simulation works!")
            else:
                print("\n❌ API simulation failed - no context retrieved")
                
            return response_data.get('context_used', 0) > 0
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    asyncio.run(simulate_api_endpoint())
