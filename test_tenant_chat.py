#!/usr/bin/env python3
"""
Test script to verify tenant isolation in chat functionality.
"""

import asyncio
import aiohttp
import json
import sys
from typing import Dict, Any

# Configuration
BASE_URL = "http://localhost:4000"
TENANT_API_KEY = "bmi_imhotep_8efd46a77458466b"  # Imhotep Academy tenant API key

async def test_chat_with_tenant(session: aiohttp.ClientSession, message: str) -> Dict[str, Any]:
    """Test chat functionality with tenant authentication."""
    
    headers = {
        "Authorization": f"Bearer {TENANT_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "message": message,
        "use_history": True,
        "max_context_chunks": 5
    }
    
    try:
        async with session.post(
            f"{BASE_URL}/api/chat",
            headers=headers,
            json=payload
        ) as response:
            if response.status == 200:
                result = await response.json()
                return result
            else:
                error_text = await response.text()
                print(f"❌ Chat request failed with status {response.status}: {error_text}")
                return {"error": f"HTTP {response.status}: {error_text}"}
                
    except Exception as e:
        print(f"❌ Exception during chat request: {str(e)}")
        return {"error": str(e)}

async def test_chat_without_tenant(session: aiohttp.ClientSession, message: str) -> Dict[str, Any]:
    """Test chat functionality without tenant authentication."""
    
    headers = {
        "Content-Type": "application/json"
    }
    
    payload = {
        "message": message,
        "use_history": True,
        "max_context_chunks": 5
    }
    
    try:
        async with session.post(
            f"{BASE_URL}/api/chat",
            headers=headers,
            json=payload
        ) as response:
            if response.status == 200:
                result = await response.json()
                return result
            else:
                error_text = await response.text()
                print(f"❌ Chat request failed with status {response.status}: {error_text}")
                return {"error": f"HTTP {response.status}: {error_text}"}
                
    except Exception as e:
        print(f"❌ Exception during chat request: {str(e)}")
        return {"error": str(e)}

async def check_server_health(session: aiohttp.ClientSession) -> bool:
    """Check if the server is running."""
    try:
        async with session.get(f"{BASE_URL}/health") as response:
            if response.status == 200:
                health_data = await response.json()
                print(f"✅ Server is healthy: {health_data.get('status', 'unknown')}")
                return True
            else:
                print(f"❌ Server health check failed: {response.status}")
                return False
    except Exception as e:
        print(f"❌ Cannot connect to server: {str(e)}")
        return False

async def main():
    """Main test function."""
    print("🧪 Testing tenant isolation in chat functionality...")
    print(f"🔗 Server URL: {BASE_URL}")
    print(f"🔑 Tenant API Key: {TENANT_API_KEY}")
    print()
    
    async with aiohttp.ClientSession() as session:
        # Check server health
        print("1️⃣ Checking server health...")
        if not await check_server_health(session):
            print("❌ Server is not available. Please start the server first.")
            sys.exit(1)
        print()
        
        # Test message about ECA
        test_message = "talk to me about ECA"
        
        # Test with tenant authentication
        print("2️⃣ Testing chat WITH tenant authentication...")
        print(f"📝 Message: '{test_message}'")
        result_with_tenant = await test_chat_with_tenant(session, test_message)
        
        if "error" not in result_with_tenant:
            print(f"✅ Chat with tenant successful!")
            print(f"📊 Context used: {result_with_tenant.get('context_used', 0)}")
            print(f"📚 Sources: {len(result_with_tenant.get('sources', []))}")
            print(f"💬 Response: {result_with_tenant.get('message', 'No message')[:100]}...")
        else:
            print(f"❌ Chat with tenant failed: {result_with_tenant['error']}")
        print()
        
        # Test without tenant authentication
        print("3️⃣ Testing chat WITHOUT tenant authentication...")
        print(f"📝 Message: '{test_message}'")
        result_without_tenant = await test_chat_without_tenant(session, test_message)
        
        if "error" not in result_without_tenant:
            print(f"✅ Chat without tenant successful!")
            print(f"📊 Context used: {result_without_tenant.get('context_used', 0)}")
            print(f"📚 Sources: {len(result_without_tenant.get('sources', []))}")
            print(f"💬 Response: {result_without_tenant.get('message', 'No message')[:100]}...")
        else:
            print(f"❌ Chat without tenant failed: {result_without_tenant['error']}")
        print()
        
        # Compare results
        print("4️⃣ Comparing results...")
        if "error" not in result_with_tenant and "error" not in result_without_tenant:
            context_with = result_with_tenant.get('context_used', 0)
            context_without = result_without_tenant.get('context_used', 0)
            
            print(f"📊 Context chunks with tenant: {context_with}")
            print(f"📊 Context chunks without tenant: {context_without}")
            
            if context_with > context_without:
                print("✅ Tenant isolation appears to be working - tenant has access to more context!")
            elif context_with == context_without == 0:
                print("⚠️ Both requests returned 0 context - this might indicate an issue")
            else:
                print("❓ Results are unclear - need further investigation")
        else:
            print("❌ Cannot compare results due to errors in one or both requests")

if __name__ == "__main__":
    asyncio.run(main())
