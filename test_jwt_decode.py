#!/usr/bin/env python3
"""
Test JWT token decoding to see what tenant information is contained
"""

import asyncio
import aiohttp
import json
from jose import jwt

async def test_jwt_decode():
    print("🔍 Testing JWT token decoding...")
    
    # First, login as tenant admin to get JWT token
    login_payload = {
        "tenant_slug_or_id": "exco",
        "username_or_email": "exco.admin",
        "password": "Exco123!"
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            # Step 1: Login to get JWT token
            print("🔄 Logging in to get JWT token...")
            
            async with session.post(
                "http://localhost:4000/api/tenant/auth/login",
                headers={"Content-Type": "application/json"},
                json=login_payload
            ) as login_response:
                
                if login_response.status == 200:
                    login_result = await login_response.json()
                    jwt_token = login_result.get("access_token")
                    print(f"✅ Login successful!")
                    print(f"🔑 JWT Token: {jwt_token}")
                    
                    # Step 2: Decode JWT token to see contents
                    print("\n🔄 Decoding JWT token...")
                    
                    try:
                        # Decode without verification to see contents
                        decoded = jwt.get_unverified_claims(jwt_token)
                        print(f"📊 JWT Claims: {json.dumps(decoded, indent=2)}")
                        
                        # Check specific fields
                        print(f"\n🔍 Key fields:")
                        print(f"  Role: {decoded.get('role', 'N/A')}")
                        print(f"  Tenant ID: {decoded.get('tenant_id', 'N/A')}")
                        print(f"  Tenant Slug: {decoded.get('tenant_slug', 'N/A')}")
                        print(f"  Subject: {decoded.get('sub', 'N/A')}")
                        
                        # Compare with expected tenant ID
                        expected_tenant_id = "3c3d400c-a1ce-4c38-a9c4-3c2bd0f7c963"
                        actual_tenant_id = decoded.get('tenant_id')
                        
                        print(f"\n🔍 Tenant ID comparison:")
                        print(f"  Expected: {expected_tenant_id}")
                        print(f"  Actual:   {actual_tenant_id}")
                        print(f"  Match:    {expected_tenant_id == actual_tenant_id}")
                        
                    except Exception as decode_error:
                        print(f"❌ Error decoding JWT: {decode_error}")
                        
                else:
                    error_text = await login_response.text()
                    print(f"❌ Login failed: {login_response.status} - {error_text}")
                    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_jwt_decode())
