#!/usr/bin/env python3
"""
Debug tenant_id processing in the API.
"""

import requests
import json

def test_tenant_debug():
    """Test tenant_id processing with different approaches."""
    
    print("🔍 Debugging tenant_id processing...")
    
    # Test 1: With tenant_id in body
    payload1 = {
        "message": "talk to me about ECA",
        "tenant_id": "a16f0313-4b24-4016-a75b-326207569a02",
        "use_history": True,
        "max_context_chunks": 5
    }
    
    # Test 2: With API key in header (if we have one)
    headers2 = {
        "Content-Type": "application/json",
        "X-API-Key": "bmi_imhotep_8efd46a77458466b"
    }
    
    payload2 = {
        "message": "talk to me about ECA",
        "use_history": True,
        "max_context_chunks": 5
    }
    
    try:
        print("\n📤 Test 1: tenant_id in body")
        print(f"   Payload: {json.dumps(payload1, indent=2)}")
        
        response1 = requests.post(
            "http://localhost:3006/api/chat",
            json=payload1,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"   Status: {response1.status_code}")
        if response1.status_code == 200:
            result1 = response1.json()
            print(f"   Context used: {result1.get('context_used', 0)}")
            print(f"   Sources count: {len(result1.get('sources', []))}")
        
        print("\n📤 Test 2: API key in header")
        print(f"   Headers: {headers2}")
        print(f"   Payload: {json.dumps(payload2, indent=2)}")
        
        response2 = requests.post(
            "http://localhost:3006/api/chat",
            json=payload2,
            headers=headers2,
            timeout=30
        )
        
        print(f"   Status: {response2.status_code}")
        if response2.status_code == 200:
            result2 = response2.json()
            print(f"   Context used: {result2.get('context_used', 0)}")
            print(f"   Sources count: {len(result2.get('sources', []))}")
            
    except Exception as e:
        print(f"\n❌ Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_tenant_debug()
