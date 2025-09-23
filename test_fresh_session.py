#!/usr/bin/env python3
"""
Test with fresh session ID to avoid conflicts.
"""

import requests
import json
import uuid

def test_fresh_session():
    """Test with fresh session ID."""
    
    print("🧪 Testing with fresh session ID...")
    
    # Generate a completely fresh session ID
    fresh_session_id = f"fresh_test_{uuid.uuid4().hex[:8]}"
    
    payload = {
        "message": "talk to me about ECA",
        "session_id": fresh_session_id,
        "tenant_id": "a16f0313-4b24-4016-a75b-326207569a02",
        "use_history": True,
        "max_context_chunks": 5
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        print(f"📤 Sending request with fresh session: {fresh_session_id}")
        print(f"   Payload: {json.dumps(payload, indent=2)}")
        
        response = requests.post(
            "http://localhost:4000/api/chat",
            json=payload,
            headers=headers,
            timeout=30
        )
        
        print(f"\n📥 Response:")
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n📊 Response Data:")
            print(f"   Context used: {result.get('context_used', 0)}")
            print(f"   Sources count: {len(result.get('sources', []))}")
            print(f"   Response time: {result.get('response_time_ms', 0)}ms")
            
            if result.get('context_used', 0) > 0:
                print("\n🎉 SUCCESS! Context retrieved with fresh session!")
            else:
                print("\n❌ No context retrieved with fresh session")
                
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"\n❌ Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_fresh_session()
