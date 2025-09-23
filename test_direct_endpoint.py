#!/usr/bin/env python3
"""
Test the new /api/chat/direct endpoint.
"""
import requests
import json

def test_direct_endpoint():
    print("🔍 Testing /api/chat/direct endpoint...")
    
    # Test 1: tenant_id in body
    url = "http://localhost:3006/api/chat/direct"
    payload = {
        "message": "talk to me about ECA",
        "tenant_id": "a16f0313-4b24-4016-a75b-326207569a02",
        "use_history": True,
        "max_context_chunks": 5
    }
    headers = {"Content-Type": "application/json"}
    
    try:
        print(f"\n📤 Test 1: tenant_id in body")
        print(f"   URL: {url}")
        print(f"   Payload: {json.dumps(payload, indent=2)}")
        
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ SUCCESS!")
            print(f"   Message length: {len(result.get('message', ''))}")
            print(f"   Context used: {result.get('context_used', 0)}")
            print(f"   Sources count: {len(result.get('sources', []))}")
            print(f"   Tokens used: {result.get('tokens_used', 0)}")
            
            if result.get('sources'):
                print(f"   First source: {result['sources'][0].get('document_info', {}).get('filename', 'Unknown')}")
            else:
                print(f"   ⚠️ No sources retrieved")
        else:
            print(f"   ❌ Error: {response.text}")
            
    except Exception as e:
        print(f"   ❌ Exception: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 2: API key in header
    try:
        print(f"\n📤 Test 2: API key in header")
        payload2 = {
            "message": "talk to me about ECA",
            "use_history": True,
            "max_context_chunks": 5
        }
        headers2 = {
            "Content-Type": "application/json",
            "X-API-Key": "bmi_imhotep_8efd46a77458466b"
        }
        
        print(f"   URL: {url}")
        print(f"   Payload: {json.dumps(payload2, indent=2)}")
        print(f"   Headers: {headers2}")
        
        response2 = requests.post(url, json=payload2, headers=headers2, timeout=30)
        print(f"   Status: {response2.status_code}")
        
        if response2.status_code == 200:
            result2 = response2.json()
            print(f"   ✅ SUCCESS!")
            print(f"   Message length: {len(result2.get('message', ''))}")
            print(f"   Context used: {result2.get('context_used', 0)}")
            print(f"   Sources count: {len(result2.get('sources', []))}")
            print(f"   Tokens used: {result2.get('tokens_used', 0)}")
            
            if result2.get('sources'):
                print(f"   First source: {result2['sources'][0].get('document_info', {}).get('filename', 'Unknown')}")
            else:
                print(f"   ⚠️ No sources retrieved")
        else:
            print(f"   ❌ Error: {response2.text}")
            
    except Exception as e:
        print(f"   ❌ Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_direct_endpoint()
