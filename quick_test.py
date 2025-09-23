#!/usr/bin/env python3
"""
Quick test of the chat functionality.
"""

import asyncio
import aiohttp

async def test_chat():
    async with aiohttp.ClientSession() as session:
        headers = {'Authorization': 'Bearer bmi_imhotep_8efd46a77458466b'}
        payload = {'message': 'talk to me about ECA', 'use_history': True, 'max_context_chunks': 5}
        
        try:
            async with session.post('http://localhost:4000/api/chat', headers=headers, json=payload, timeout=30) as response:
                result = await response.json()
                print(f'Status: {response.status}')
                print(f'Context used: {result.get("context_used", 0)}')
                print(f'Sources: {len(result.get("sources", []))}')
                print(f'Message: {result.get("message", "No message")[:200]}...')
                
                if result.get("context_used", 0) > 0:
                    print("🎉 SUCCESS! Context is being retrieved!")
                else:
                    print("❌ Still no context being retrieved")
                    
        except Exception as e:
            print(f'Error: {e}')

if __name__ == "__main__":
    asyncio.run(test_chat())
