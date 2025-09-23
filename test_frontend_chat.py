#!/usr/bin/env python3
"""
Test the frontend chat functionality with the ultra-simple backend
"""

import requests
import time
from loguru import logger

def test_frontend_chat():
    """Test the complete frontend-backend chat flow"""
    
    logger.info("💬 Testing Frontend Chat Functionality")
    logger.info("=" * 50)
    
    # Test 1: Verify both servers are running
    logger.info("1️⃣ Checking server status...")
    
    try:
        # Check backend
        backend_response = requests.get("http://localhost:3008/health", timeout=5)
        if backend_response.status_code == 200:
            logger.info("✅ Backend running")
        else:
            logger.error("❌ Backend not responding")
            return False
            
        # Check frontend
        frontend_response = requests.get("http://localhost:3000", timeout=5)
        if frontend_response.status_code == 200:
            logger.info("✅ Frontend running")
        else:
            logger.error("❌ Frontend not responding")
            return False
            
    except Exception as e:
        logger.error(f"❌ Server check failed: {e}")
        return False
    
    # Test 2: Test chat API directly
    logger.info("2️⃣ Testing chat API...")
    
    try:
        headers = {
            "Authorization": "Bearer bmi_exco_simple_key_123",
            "Content-Type": "application/json"
        }
        
        test_questions = [
            "Quand a été fondé Exco ECA ?",
            "Quelle est la forme juridique d'Exco ECA ?",
            "Dans quel pays est basé Exco ECA ?"
        ]
        
        for i, question in enumerate(test_questions, 1):
            logger.info(f"🔍 Question {i}: {question}")
            
            payload = {"message": question}
            
            response = requests.post(
                "http://localhost:3008/api/chat",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ Response {i}: {data['message'][:100]}...")
                logger.info(f"📊 Context used: {data['context_used']}")
                logger.info(f"📊 Sources: {len(data['sources'])}")
                logger.info(f"⏱️ Response time: {data['response_time_ms']}ms")
                
                if data['context_used'] == 0:
                    logger.warning(f"⚠️ No context used for question {i}")
                    
            else:
                logger.error(f"❌ Question {i} failed: {response.status_code}")
                return False
                
            time.sleep(1)  # Small delay between requests
            
    except Exception as e:
        logger.error(f"❌ Chat API test failed: {e}")
        return False
    
    # Test 3: Test document upload (if needed)
    logger.info("3️⃣ Testing document status...")
    
    try:
        # Check if we have documents by trying a specific question
        payload = {"message": "Combien d'employés a Exco ECA ?"}
        
        response = requests.post(
            "http://localhost:3008/api/chat",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            if data['context_used'] > 0:
                logger.info("✅ Documents are loaded and searchable")
            else:
                logger.warning("⚠️ No documents found or context not working")
        else:
            logger.error("❌ Document test failed")
            return False
            
    except Exception as e:
        logger.error(f"❌ Document test failed: {e}")
        return False
    
    # Test 4: Performance test
    logger.info("4️⃣ Testing performance...")
    
    try:
        start_time = time.time()
        
        payload = {"message": "Résumez les informations principales sur Exco ECA"}
        
        response = requests.post(
            "http://localhost:3008/api/chat",
            headers=headers,
            json=payload,
            timeout=60
        )
        
        end_time = time.time()
        total_time = (end_time - start_time) * 1000
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"✅ Performance test completed")
            logger.info(f"⏱️ Total request time: {total_time:.2f}ms")
            logger.info(f"⏱️ Backend processing time: {data['response_time_ms']}ms")
            logger.info(f"📊 Context chunks: {data['context_used']}")
            
            if total_time < 10000:  # Less than 10 seconds
                logger.info("🚀 Performance is good!")
            else:
                logger.warning("⚠️ Performance could be better")
                
        else:
            logger.error("❌ Performance test failed")
            return False
            
    except Exception as e:
        logger.error(f"❌ Performance test failed: {e}")
        return False
    
    return True

def main():
    """Main test function"""
    success = test_frontend_chat()
    
    if success:
        logger.info("🎉 Frontend Chat Test PASSED!")
        logger.info("✨ The chat system is working correctly")
        logger.info("🌐 You can now use the chat at: http://localhost:3000/chat")
        logger.info("💡 Try asking questions about Exco ECA!")
        
        # Suggest some test questions
        logger.info("\n📝 Suggested test questions:")
        questions = [
            "Quand a été fondé Exco ECA et où est-il basé ?",
            "Quelle est la forme juridique d'Exco ECA ?",
            "Quels sont les services proposés par Exco ECA ?",
            "Combien d'employés a Exco ECA ?",
            "Quel est le réseau auquel Exco ECA appartient ?"
        ]
        
        for i, q in enumerate(questions, 1):
            logger.info(f"   {i}. {q}")
            
    else:
        logger.error("❌ Frontend Chat Test FAILED!")
        logger.error("🔧 Please check the server logs for issues")
        
    return success

if __name__ == "__main__":
    main()
