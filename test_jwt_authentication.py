#!/usr/bin/env python3
"""
Test the HTTP chat endpoint with JWT authentication (tenant admin token)
"""

import asyncio
import aiohttp
import json

async def test_jwt_authentication():
    print("🔍 Testing HTTP chat endpoint with JWT authentication...")
    
    # First, login as tenant admin to get JWT token
    login_payload = {
        "tenant_slug_or_id": "exco",
        "username_or_email": "exco.admin",
        "password": "Exco123!"
    }
    
    print(f"🔐 Logging in as tenant admin...")
    print(f"📊 Login payload: {json.dumps(login_payload, indent=2)}")
    
    try:
        async with aiohttp.ClientSession() as session:
            # Step 1: Login to get JWT token
            print("\n🔄 Step 1: Logging in to get JWT token...")
            
            async with session.post(
                "http://localhost:4000/api/tenant/auth/login",
                headers={"Content-Type": "application/json"},
                json=login_payload
            ) as login_response:
                print(f"📊 Login response status: {login_response.status}")
                
                if login_response.status == 200:
                    login_result = await login_response.json()
                    jwt_token = login_result.get("access_token")
                    print(f"✅ Login successful!")
                    print(f"🔑 JWT Token: {jwt_token[:50]}...")
                    
                    # Step 2: Use JWT token for chat
                    print("\n🔄 Step 2: Using JWT token for chat...")
                    
                    chat_headers = {
                        "Authorization": f"Bearer {jwt_token}",
                        "Content-Type": "application/json"
                    }
                    
                    chat_payload = {
                        "message": "C'est quoi ExcoEca?",
                        "session_id": "test_jwt_session_123",
                        "use_history": True,
                        "max_context_chunks": 5
                    }
                    
                    print(f"📝 Chat message: {chat_payload['message']}")
                    print(f"🔑 Using JWT token for authentication")
                    
                    async with session.post(
                        "http://localhost:4000/api/chat",
                        headers=chat_headers,
                        json=chat_payload
                    ) as chat_response:
                        print(f"📊 Chat response status: {chat_response.status}")
                        
                        if chat_response.status == 200:
                            chat_result = await chat_response.json()
                            print(f"\n✅ CHAT SUCCESS!")
                            print(f"📚 Context used: {chat_result.get('context_used', 0)}")
                            print(f"📄 Sources: {len(chat_result.get('sources', []))}")
                            print(f"💬 Message length: {len(chat_result.get('message', ''))}")
                            print(f"🔍 Message preview: {chat_result.get('message', 'No message')[:200]}...")
                            
                            # Check sources details
                            sources = chat_result.get('sources', [])
                            if sources:
                                print(f"\n📄 Source details:")
                                for i, source in enumerate(sources[:3]):
                                    print(f"  {i+1}. Document ID: {source.get('document_id', 'N/A')}")
                                    print(f"     Filename: {source.get('filename', 'N/A')}")
                                    print(f"     Relevance: {source.get('relevance_score', 'N/A')}")
                            else:
                                print(f"\n❌ No sources found!")
                                
                        else:
                            error_text = await chat_response.text()
                            print(f"\n❌ CHAT FAILED!")
                            print(f"Status: {chat_response.status}")
                            print(f"Error: {error_text}")
                            
                else:
                    error_text = await login_response.text()
                    print(f"\n❌ LOGIN FAILED!")
                    print(f"Status: {login_response.status}")
                    print(f"Error: {error_text}")
                    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_jwt_authentication())
