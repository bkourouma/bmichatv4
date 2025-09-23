#!/usr/bin/env python3
import requests

print("🧪 Testing Ultra-Simple Backend")
print("=" * 40)

# Test 1: Health check
print("1. Testing health...")
try:
    response = requests.get('http://localhost:3008/health', timeout=5)
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
except Exception as e:
    print(f"   Error: {e}")

# Test 2: Chat
print("\n2. Testing chat...")
try:
    headers = {
        'Authorization': 'Bearer bmi_exco_simple_key_123', 
        'Content-Type': 'application/json'
    }
    payload = {'message': 'Quand a été fondé Exco ECA ?'}
    
    response = requests.post(
        'http://localhost:3008/api/chat', 
        headers=headers, 
        json=payload, 
        timeout=30
    )
    
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"   Message: {data['message']}")
        print(f"   Context: {data['context_used']}")
        print(f"   Sources: {len(data['sources'])}")
        print("   ✅ Chat working!")
    else:
        print(f"   Error: {response.text}")
        
except Exception as e:
    print(f"   Error: {e}")

print("\n🎉 Test complete!")
