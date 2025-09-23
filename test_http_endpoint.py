#!/usr/bin/env python3
"""
Test the HTTP chat endpoint with proper authentication
"""

import asyncio
import aiohttp
import json

async def test_chat_endpoint():
    print("🔍 Testing HTTP chat endpoint with authentication...")
    
    # Test parameters
    api_key = "bmi_exco_1da7afba867547ec"
    message = "C'est quoi ExcoEca?"
    session_id = "test_session_123"
    
    # Headers with authentication
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    # Request payload
    payload = {
        "message": message,
        "session_id": session_id,
        "use_history": True,
        "max_context_chunks": 5
    }
    
    print(f"📝 Message: {message}")
    print(f"🔑 API Key: {api_key}")
    print(f"📊 Payload: {json.dumps(payload, indent=2)}")
    
    try:
        async with aiohttp.ClientSession() as session:
            print("\n🔄 Sending request to /api/chat...")
            
            async with session.post(
                "http://localhost:4000/api/chat",
                headers=headers,
                json=payload
            ) as response:
                print(f"📊 Response status: {response.status}")
                
                if response.status == 200:
                    result = await response.json()
                    print(f"\n✅ SUCCESS!")
                    print(f"📚 Context used: {result.get('context_used', 0)}")
                    print(f"📄 Sources: {len(result.get('sources', []))}")
                    print(f"💬 Message length: {len(result.get('message', ''))}")
                    print(f"🔍 Message preview: {result.get('message', 'No message')[:200]}...")
                    
                    # Check sources details
                    sources = result.get('sources', [])
                    if sources:
                        print(f"\n📄 Source details:")
                        for i, source in enumerate(sources[:3]):
                            print(f"  {i+1}. Document ID: {source.get('document_id', 'N/A')}")
                            print(f"     Filename: {source.get('filename', 'N/A')}")
                            print(f"     Relevance: {source.get('relevance_score', 'N/A')}")
                    else:
                        print(f"\n❌ No sources found!")
                        
                else:
                    error_text = await response.text()
                    print(f"\n❌ FAILED!")
                    print(f"Status: {response.status}")
                    print(f"Error: {error_text}")
                    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_chat_endpoint())
