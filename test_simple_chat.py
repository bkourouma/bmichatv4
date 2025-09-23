#!/usr/bin/env python3
"""
Simple chat test.
"""

import requests
import json

def test_simple_chat():
    """Test simple chat."""
    
    print("🧪 Testing simple chat...")
    
    payload = {
        "message": "talk to me about ECA",
        "tenant_id": "a16f0313-4b24-4016-a75b-326207569a02"
    }
    
    # No authentication headers - rely on tenant_id in body
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        print("📤 Sending request...")
        response = requests.post(
            "http://localhost:4000/api/chat",
            json=payload,
            headers=headers,
            timeout=30
        )
        
        print(f"📥 Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Response received!")
            print(f"📝 Message: {result.get('message', '')[:100]}...")
            print(f"🔍 Context used: {result.get('context_used', 0)}")
            print(f"📄 Sources: {len(result.get('sources', []))}")
            print(f"⏱️ Response time: {result.get('response_time_ms', 0)}ms")
            print(f"🎯 Tokens used: {result.get('tokens_used', 0)}")
            
            if result.get('sources'):
                print(f"\n📄 Sources found:")
                for i, source in enumerate(result['sources']):
                    print(f"   {i+1}. {source.get('filename', 'Unknown')} (score: {source.get('relevance_score', 'N/A')})")
            
            if result.get('context_used', 0) > 0:
                print("\n🎉 SUCCESS! Context retrieved!")
            else:
                print("\n❌ No context retrieved")
                
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_simple_chat()
