#!/usr/bin/env python3
"""
Simple test script to check the chat API functionality
"""

import requests
import json
import sys

def test_chat_api():
    """Test the chat API endpoint"""
    url = "http://localhost:3006/api/chat"
    
    # Test payload
    payload = {
        "message": "Hello, this is a test message. Can you help me?"
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        print("🧪 Testing chat API...")
        print(f"URL: {url}")
        print(f"Payload: {json.dumps(payload, indent=2)}")
        
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        print(f"\n📊 Response Status: {response.status_code}")
        print(f"📊 Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ Success! Response:")
            print(json.dumps(data, indent=2))
            
            # Check required fields
            required_fields = ['message', 'session_id', 'message_id', 'timestamp']
            missing_fields = [field for field in required_fields if field not in data]
            
            if missing_fields:
                print(f"\n⚠️ Missing required fields: {missing_fields}")
            else:
                print(f"\n✅ All required fields present")
                
        else:
            print(f"\n❌ Error: {response.status_code}")
            try:
                error_data = response.json()
                print(json.dumps(error_data, indent=2))
            except:
                print(response.text)
                
    except requests.exceptions.ConnectionError:
        print("❌ Connection error - is the backend running on port 3006?")
        return False
    except requests.exceptions.Timeout:
        print("❌ Request timeout")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False
        
    return response.status_code == 200

def test_health_endpoint():
    """Test the health endpoint"""
    url = "http://localhost:3006/health"
    
    try:
        print("\n🏥 Testing health endpoint...")
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

if __name__ == "__main__":
    print("🚀 BMI Chat API Test Suite")
    print("=" * 50)
    
    # Test health first
    health_ok = test_health_endpoint()
    
    if health_ok:
        # Test chat API
        chat_ok = test_chat_api()
        
        if chat_ok:
            print("\n🎉 All tests passed!")
            sys.exit(0)
        else:
            print("\n💥 Chat API test failed!")
            sys.exit(1)
    else:
        print("\n💥 Health check failed!")
        sys.exit(1)
