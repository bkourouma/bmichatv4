import requests
import json

url = "http://localhost:3006/api/chat/direct"
payload = {
    "message": "talk to me about ECA",
    "tenant_id": "a16f0313-4b24-4016-a75b-326207569a02",
    "use_history": True,
    "max_context_chunks": 5
}
headers = {"Content-Type": "application/json"}

print("Testing /api/chat/direct...")
response = requests.post(url, json=payload, headers=headers, timeout=30)
print(f"Status: {response.status_code}")

if response.status_code == 200:
    result = response.json()
    print(f"SUCCESS! Sources: {len(result.get('sources', []))}")
    print(f"Context used: {result.get('context_used', 0)}")
    if result.get('sources'):
        print(f"First source: {result['sources'][0].get('document_info', {}).get('filename', 'Unknown')}")
else:
    print(f"Error: {response.text}")
