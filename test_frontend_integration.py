#!/usr/bin/env python3
"""
Test frontend integration with the new ultra-simple backend
"""

import requests
import time
from loguru import logger

def test_frontend_backend_integration():
    """Test that frontend can communicate with the new backend"""
    
    logger.info("🧪 Testing Frontend-Backend Integration")
    logger.info("=" * 50)
    
    # Test 1: Backend health check
    logger.info("1️⃣ Testing backend health...")
    try:
        response = requests.get("http://localhost:3008/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            logger.info(f"✅ Backend healthy: {data}")
        else:
            logger.error(f"❌ Backend health check failed: {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"❌ Backend not accessible: {e}")
        return False
    
    # Test 2: Frontend accessibility
    logger.info("2️⃣ Testing frontend accessibility...")
    try:
        response = requests.get("http://localhost:3000", timeout=5)
        if response.status_code == 200:
            logger.info("✅ Frontend accessible")
        else:
            logger.error(f"❌ Frontend not accessible: {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"❌ Frontend not accessible: {e}")
        return False
    
    # Test 3: API call with default authentication
    logger.info("3️⃣ Testing API call with default authentication...")
    try:
        headers = {
            "Authorization": "Bearer bmi_exco_simple_key_123",
            "Content-Type": "application/json"
        }
        
        payload = {
            "message": "Test message from frontend integration test"
        }
        
        response = requests.post(
            "http://localhost:3008/api/chat", 
            headers=headers, 
            json=payload, 
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            logger.info("✅ API call successful")
            logger.info(f"📝 Response: {data['message'][:100]}...")
            logger.info(f"📊 Context used: {data['context_used']}")
        else:
            logger.error(f"❌ API call failed: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"❌ API call error: {e}")
        return False
    
    # Test 4: Test with Exco ECA question
    logger.info("4️⃣ Testing with Exco ECA question...")
    try:
        payload = {
            "message": "Quand a été fondé Exco ECA?"
        }
        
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
                logger.info("🎉 Context retrieval working!")
                return True
            else:
                logger.warning("⚠️ No context retrieved")
                return False
        else:
            logger.error(f"❌ Exco ECA question failed: {response.status_code}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Exco ECA question error: {e}")
        return False

def main():
    """Main test function"""
    success = test_frontend_backend_integration()
    
    if success:
        logger.info("🎉 Frontend-Backend Integration Test PASSED!")
        logger.info("✨ The frontend should now work with the new ultra-simple backend")
        logger.info("🌐 Frontend: http://localhost:3000/chat")
        logger.info("🔧 Backend: http://localhost:3008")
        logger.info("📚 API Docs: http://localhost:3008/docs")
    else:
        logger.error("❌ Frontend-Backend Integration Test FAILED!")
        
    return success

if __name__ == "__main__":
    main()
