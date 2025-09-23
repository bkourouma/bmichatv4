#!/usr/bin/env python3
"""
Upload test document for tenant.
"""

import asyncio
import aiohttp
import sys
from pathlib import Path

# Configuration
BASE_URL = "http://localhost:4000"
TENANT_API_KEY = "bmi_imhotep_8efd46a77458466b"  # Imhotep Academy
DOCUMENT_PATH = "test_eca_document.txt"

async def upload_document(session: aiohttp.ClientSession) -> dict:
    """Upload document to the tenant."""
    
    headers = {
        "Authorization": f"Bearer {TENANT_API_KEY}"
    }
    
    # Read the document file
    document_path = Path(DOCUMENT_PATH)
    if not document_path.exists():
        print(f"❌ Document file not found: {DOCUMENT_PATH}")
        return {"error": "File not found"}
    
    try:
        with open(document_path, 'rb') as f:
            data = aiohttp.FormData()
            data.add_field('file', f, filename=document_path.name, content_type='text/plain')
            data.add_field('keywords', 'ECA, Exco, solution, entreprise')
            
            async with session.post(
                f"{BASE_URL}/api/documents/upload",
                headers=headers,
                data=data
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    return result
                else:
                    error_text = await response.text()
                    print(f"❌ Upload failed with status {response.status}: {error_text}")
                    return {"error": f"HTTP {response.status}: {error_text}"}
                    
    except Exception as e:
        print(f"❌ Exception during upload: {str(e)}")
        return {"error": str(e)}

async def check_server_health(session: aiohttp.ClientSession) -> bool:
    """Check if the server is running."""
    try:
        async with session.get(f"{BASE_URL}/health") as response:
            if response.status == 200:
                health_data = await response.json()
                print(f"✅ Server is healthy: {health_data.get('status', 'unknown')}")
                return True
            else:
                print(f"❌ Server health check failed: {response.status}")
                return False
    except Exception as e:
        print(f"❌ Cannot connect to server: {str(e)}")
        return False

async def main():
    """Main function."""
    print("📄 Uploading test document for tenant...")
    print(f"🔗 Server URL: {BASE_URL}")
    print(f"🔑 Tenant API Key: {TENANT_API_KEY}")
    print(f"📁 Document: {DOCUMENT_PATH}")
    print()
    
    async with aiohttp.ClientSession() as session:
        # Check server health
        print("1️⃣ Checking server health...")
        if not await check_server_health(session):
            print("❌ Server is not available. Please start the server first.")
            sys.exit(1)
        print()
        
        # Upload document
        print("2️⃣ Uploading document...")
        result = await upload_document(session)
        
        if "error" not in result:
            print("✅ Document uploaded successfully!")
            print(f"📄 Document ID: {result.get('id', 'Unknown')}")
            print(f"📝 Filename: {result.get('filename', 'Unknown')}")
            print(f"📊 Status: {result.get('status', 'Unknown')}")
            print(f"🏢 Tenant ID: {result.get('tenant_id', 'Unknown')}")
            print()
            print("⏳ Document is being processed. Please wait a few moments before testing chat.")
        else:
            print(f"❌ Document upload failed: {result['error']}")

if __name__ == "__main__":
    asyncio.run(main())
