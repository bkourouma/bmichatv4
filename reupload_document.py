#!/usr/bin/env python3
import requests

print("📄 Re-uploading Exco ECA document...")

headers = {'Authorization': 'Bearer bmi_exco_1da7afba867547ec'}

try:
    with open('docs/Exco ECA – Présentation Générale et Analyse Approfondie.pdf', 'rb') as f:
        files = {'file': ('Exco ECA – Présentation Générale et Analyse Approfondie.pdf', f, 'application/pdf')}
        
        response = requests.post(
            'http://localhost:4000/api/documents',
            headers=headers,
            files=files,
            timeout=120
        )

    if response.status_code == 200:
        data = response.json()
        print(f"✅ Document uploaded: {data['document_id']}")
        print(f"📝 Message: {data['message']}")
    else:
        print(f"❌ Upload failed: {response.status_code}")
        print(f"Error: {response.text}")
        
except Exception as e:
    print(f"❌ Error: {e}")
