#!/usr/bin/env python3
"""
Test HTTP endpoint with debugging.
"""

import asyncio
import aiohttp
import json

async def test_http_debug():
    """Test HTTP endpoint with detailed debugging."""
    
    print("🧪 Testing HTTP endpoint with debugging...")
    
    async with aiohttp.ClientSession() as session:
        # Test with tenant_id in request body (no Authorization header)
        headers = {
            "Content-Type": "application/json"
        }
        
        payload = {
            "message": "talk to me about ECA",
            "use_history": True,
            "max_context_chunks": 5,
            "tenant_id": "a16f0313-4b24-4016-a75b-326207569a02"  # Imhotep Academy
        }
        
        print(f"📤 Sending request:")
        print(f"   URL: http://localhost:4000/api/chat")
        print(f"   Headers: {headers}")
        print(f"   Payload: {json.dumps(payload, indent=2)}")
        
        try:
            async with session.post(
                "http://localhost:4000/api/chat",
                headers=headers,
                json=payload,
                timeout=30
            ) as response:
                print(f"\n📥 Response received:")
                print(f"   Status: {response.status}")
                print(f"   Headers: {dict(response.headers)}")
                
                result = await response.json()
                print(f"   Body: {json.dumps(result, indent=2)}")
                
                if result.get('context_used', 0) > 0:
                    print("\n🎉 SUCCESS! HTTP endpoint is working!")
                else:
                    print("\n❌ HTTP endpoint not working - no context retrieved")
                    
        except Exception as e:
            print(f"❌ Error during HTTP test: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_http_debug())
