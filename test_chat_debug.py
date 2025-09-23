#!/usr/bin/env python3
"""
Debug chat API with detailed logging.
"""

import requests
import json

def test_chat_debug():
    """Test chat with detailed debugging."""
    
    print("🔍 Debugging chat API...")
    
    payload = {
        "message": "talk to me about ECA",
        "tenant_id": "a16f0313-4b24-4016-a75b-326207569a02",
        "use_history": True,
        "max_context_chunks": 5
    }
    
    # No authentication headers - rely on tenant_id in body
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        print("📤 Sending request...")
        print(f"   URL: http://localhost:3006/api/chat")
        print(f"   Headers: {headers}")
        print(f"   Payload: {json.dumps(payload, indent=2)}")
        
        response = requests.post(
            "http://localhost:3006/api/chat",
            json=payload,
            headers=headers,
            timeout=30
        )
        
        print(f"\n📥 Response:")
        print(f"   Status: {response.status_code}")
        print(f"   Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n📊 Response Data:")
            print(f"   Message length: {len(result.get('message', ''))}")
            print(f"   Context used: {result.get('context_used', 0)}")
            print(f"   Sources count: {len(result.get('sources', []))}")
            print(f"   Response time: {result.get('response_time_ms', 0)}ms")
            print(f"   Tokens used: {result.get('tokens_used', 0)}")
            
            # Print the full response for debugging
            print(f"\n🔍 FULL RESPONSE:")
            print(json.dumps(result, indent=2))
            
            if result.get('sources'):
                print(f"\n📄 Sources:")
                for i, source in enumerate(result['sources']):
                    print(f"   {i+1}. {source.get('filename', 'Unknown')} (score: {source.get('relevance_score', 'N/A')})")
            
            if result.get('context_used', 0) > 0:
                print("\n🎉 SUCCESS! Context retrieved!")
            else:
                print("\n❌ No context retrieved")
                
        else:
            print(f"\n❌ Error response:")
            print(f"   Status: {response.status_code}")
            print(f"   Text: {response.text}")
            
    except Exception as e:
        print(f"\n❌ Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_chat_debug()
