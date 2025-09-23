#!/usr/bin/env python3
"""
Test API with detailed logging to see what's happening with tenant_id.
"""

import requests
import json
import time

def test_api_with_logs():
    """Test API and show what's happening in the logs."""
    
    print("🔍 Testing API with detailed logging...")
    print("📝 This test will show us what's happening in the server logs...")
    
    payload = {
        "message": "talk to me about ECA",
        "tenant_id": "a16f0313-4b24-4016-a75b-326207569a02",
        "use_history": True,
        "max_context_chunks": 5
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        print("\n📤 Sending request to API endpoint...")
        print(f"   URL: http://localhost:4000/api/chat")
        print(f"   Payload: {json.dumps(payload, indent=2)}")
        
        # Send request
        response = requests.post(
            "http://localhost:4000/api/chat",
            json=payload,
            headers=headers,
            timeout=30
        )
        
        print(f"\n📥 Response received:")
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n📊 Response Data:")
            print(f"   Context used: {result.get('context_used', 0)}")
            print(f"   Sources count: {len(result.get('sources', []))}")
            print(f"   Response time: {result.get('response_time_ms', 0)}ms")
            
            if result.get('context_used', 0) > 0:
                print("\n🎉 SUCCESS! Context retrieved via API!")
            else:
                print("\n❌ No context retrieved via API")
                print("🔍 Check the server logs above to see what's happening...")
                
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"\n❌ Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 Starting API test...")
    print("📋 Make sure the server is running and check the logs above...")
    time.sleep(2)  # Give time to see the message
    test_api_with_logs()
