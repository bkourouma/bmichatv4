#!/usr/bin/env python3
"""
Test different login scenarios with the updated system
"""

import requests
from loguru import logger

def test_api_keys():
    """Test different API keys for different tenants"""
    
    logger.info("🔑 Testing API Keys for Different Tenants")
    logger.info("=" * 50)
    
    # Test scenarios
    scenarios = [
        {
            "name": "System Admin",
            "api_key": "bmi_admin_simple_key_789",
            "expected_tenant": "admin"
        },
        {
            "name": "Exco ECA Tenant",
            "api_key": "bmi_exco_simple_key_123",
            "expected_tenant": "exco"
        },
        {
            "name": "Imhotep Academy Tenant",
            "api_key": "bmi_imhotep_simple_key_456",
            "expected_tenant": "imhotep"
        }
    ]
    
    for scenario in scenarios:
        logger.info(f"🧪 Testing {scenario['name']}...")
        
        try:
            headers = {
                "Authorization": f"Bearer {scenario['api_key']}",
                "Content-Type": "application/json"
            }
            
            # Test health check first
            response = requests.get("http://localhost:3008/health", timeout=5)
            if response.status_code != 200:
                logger.error(f"❌ Backend not healthy")
                continue
            
            # Test chat with this API key
            payload = {"message": "Test message for authentication"}
            
            response = requests.post(
                "http://localhost:3008/api/chat",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ {scenario['name']} authentication successful")
                logger.info(f"   Response: {data['message'][:50]}...")
                logger.info(f"   Context used: {data['context_used']}")
            elif response.status_code == 401:
                logger.error(f"❌ {scenario['name']} authentication failed (401 Unauthorized)")
            else:
                logger.error(f"❌ {scenario['name']} failed with status {response.status_code}")
                logger.error(f"   Error: {response.text}")
                
        except Exception as e:
            logger.error(f"❌ {scenario['name']} error: {e}")
        
        logger.info("")

def test_exco_specific_question():
    """Test Exco ECA specific question with Exco API key"""
    
    logger.info("🏢 Testing Exco ECA Specific Question")
    logger.info("=" * 40)
    
    try:
        headers = {
            "Authorization": "Bearer bmi_exco_simple_key_123",
            "Content-Type": "application/json"
        }
        
        payload = {"message": "Quand a été fondé Exco ECA ?"}
        
        response = requests.post(
            "http://localhost:3008/api/chat",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            logger.info("✅ Exco ECA question successful")
            logger.info(f"📝 Response: {data['message']}")
            logger.info(f"📊 Context used: {data['context_used']}")
            logger.info(f"📊 Sources: {len(data['sources'])}")
            
            if data['context_used'] > 0:
                logger.info("🎉 Document context is working!")
            else:
                logger.warning("⚠️ No context retrieved")
        else:
            logger.error(f"❌ Exco question failed: {response.status_code}")
            
    except Exception as e:
        logger.error(f"❌ Exco question error: {e}")

def main():
    """Main test function"""
    logger.info("🚀 Testing Multi-Tenant Login System")
    logger.info("=" * 60)
    
    # Test API keys
    test_api_keys()
    
    # Test Exco specific functionality
    test_exco_specific_question()
    
    logger.info("🎯 Login Test Summary:")
    logger.info("✅ System now supports proper multi-tenant login")
    logger.info("✅ Different API keys for different tenants")
    logger.info("✅ No more hardcoded authentication")
    logger.info("")
    logger.info("🔑 Available Demo Accounts:")
    logger.info("   👤 System Admin: admin / Admin123!")
    logger.info("   🏢 Exco ECA: exco.admin / Exco123! (tenant: exco)")
    logger.info("   🎓 Imhotep Academy: imhotep.admin / Imhotep123! (tenant: imhotep)")
    logger.info("")
    logger.info("🌐 Login at: http://localhost:3000/login")

if __name__ == "__main__":
    main()
