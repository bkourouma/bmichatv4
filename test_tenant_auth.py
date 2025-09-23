#!/usr/bin/env python3
"""
Test tenant authentication.
"""

import asyncio
import sys
import os

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.core.database import get_db
from app.services.tenant_service import tenant_service

async def test_tenant_auth():
    """Test tenant authentication."""
    
    print("🔑 Testing tenant authentication...")
    
    api_key = "bmi_imhotep_8efd46a77458466b"
    
    try:
        async for db_session in get_db():
            # Test getting tenant by API key
            tenant = await tenant_service.get_tenant_by_api_key(api_key, db_session)
            
            if tenant:
                print(f"✅ Tenant found: {tenant.name}")
                print(f"   ID: {tenant.id}")
                print(f"   API Key: {tenant.api_key}")
                print(f"   Status: {tenant.status}")
                
                # Test tenant access validation
                has_access = await tenant_service.validate_tenant_access(tenant)
                print(f"   Has access: {has_access}")
                
            else:
                print(f"❌ No tenant found for API key: {api_key}")
                
                # List all tenants
                print("\n📋 All tenants:")
                tenants = await tenant_service.list_tenants(db_session)
                for t in tenants:
                    print(f"   - {t.name}: {t.api_key}")
            
            break  # Exit the async generator
        
    except Exception as e:
        print(f"❌ Error during tenant auth test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_tenant_auth())
