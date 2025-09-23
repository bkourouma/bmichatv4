#!/usr/bin/env python3
"""
Test the simple tenant_id approach.
"""

import asyncio
import aiohttp

async def test_simple_tenant():
    """Test chat with tenant_id in request body (no Authorization header)."""
    
    print("🧪 Testing simple tenant_id approach...")
    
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
        
        try:
            async with session.post(
                "http://localhost:4000/api/chat",
                headers=headers,
                json=payload,
                timeout=30
            ) as response:
                result = await response.json()
                
                print(f"📊 Status: {response.status}")
                print(f"📚 Context used: {result.get('context_used', 0)}")
                print(f"📄 Sources: {len(result.get('sources', []))}")
                print(f"💬 Message preview: {result.get('message', 'No message')[:200]}...")
                
                if result.get('context_used', 0) > 0:
                    print("\n🎉 SUCCESS! Simple tenant_id approach is working!")
                    print(f"✅ Found {result.get('context_used')} context chunks")
                    print(f"✅ Found {len(result.get('sources', []))} sources")
                    
                    # Show source details
                    sources = result.get('sources', [])
                    for i, source in enumerate(sources[:3]):
                        print(f"  📄 Source {i+1}: {source.get('filename', 'Unknown')}")
                else:
                    print("\n❌ No context retrieved - something is still wrong")
                    
        except Exception as e:
            print(f"❌ Error during test: {e}")

if __name__ == "__main__":
    asyncio.run(test_simple_tenant())
