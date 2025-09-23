#!/usr/bin/env python3
"""
Test the ultra-simple chat implementation
"""

import asyncio
import subprocess
import time
import requests
import os
import sys
from pathlib import Path
from loguru import logger

class UltraSimpleTest:
    def __init__(self):
        self.api_base = "http://localhost:4000"
        self.api_key = "bmi_exco_simple_key_123"
        
    def step1_start_backend(self):
        """Start the ultra-simple backend"""
        logger.info("🚀 Step 1: Starting ultra-simple backend...")
        
        try:
            cmd = [
                sys.executable, "-m", "uvicorn",
                "app.ultra_simple_api:app",
                "--host", "127.0.0.1",
                "--port", "4000",
                "--reload"
            ]

            logger.info("Starting backend on port 4000...")
            process = subprocess.Popen(cmd, cwd=Path(__file__).parent)
            
            # Wait for backend to start
            logger.info("⏳ Waiting for backend to start...")
            for i in range(15):
                try:
                    response = requests.get(f"{self.api_base}/health", timeout=2)
                    if response.status_code == 200:
                        logger.info("✅ Backend is running")
                        return process
                except:
                    pass
                
                time.sleep(2)
                logger.info(f"⏳ Still waiting... ({i+1}/15)")
            
            logger.error("❌ Backend failed to start within timeout")
            process.terminate()
            return None
            
        except Exception as e:
            logger.error(f"❌ Error starting backend: {e}")
            return None
    
    def step2_test_health(self):
        """Test health endpoint"""
        logger.info("🏥 Step 2: Testing health endpoint...")
        
        try:
            response = requests.get(f"{self.api_base}/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ Health check passed: {data}")
                return True
            else:
                logger.error(f"❌ Health check failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Health check error: {e}")
            return False
    
    def step3_test_without_auth(self):
        """Test endpoint without authentication"""
        logger.info("🧪 Step 3: Testing without authentication...")
        
        try:
            response = requests.get(f"{self.api_base}/api/test", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ Test endpoint works: {data}")
                return True
            else:
                logger.error(f"❌ Test endpoint failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Test endpoint error: {e}")
            return False
    
    def step4_upload_document(self):
        """Upload the Exco ECA document"""
        logger.info("📄 Step 4: Uploading Exco ECA document...")
        
        # Check if document exists
        doc_path = Path("docs/Exco ECA – Présentation Générale et Analyse Approfondie.pdf")
        if not doc_path.exists():
            logger.error(f"❌ Document not found: {doc_path}")
            return False
        
        try:
            url = f"{self.api_base}/api/documents"
            headers = {"Authorization": f"Bearer {self.api_key}"}
            
            with open(doc_path, 'rb') as f:
                files = {"file": (doc_path.name, f, "application/pdf")}
                
                logger.info(f"📤 Uploading {doc_path.name}...")
                response = requests.post(url, headers=headers, files=files, timeout=120)
            
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Document uploaded successfully!")
                logger.info(f"📊 Document ID: {data['document_id']}")
                logger.info(f"📊 Message: {data['message']}")
                return True
            else:
                logger.error(f"❌ Upload failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error uploading document: {e}")
            return False
    
    def step5_test_chat(self):
        """Test the chat functionality"""
        logger.info("💬 Step 5: Testing chat functionality...")
        
        try:
            url = f"{self.api_base}/api/chat"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # Test question about Exco ECA
            payload = {
                "message": "Quand a été fondé Exco ECA et où est-il basé?"
            }
            
            logger.info(f"🔍 Testing question: {payload['message']}")
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Chat test successful!")
                logger.info(f"📝 Response: {data['message']}")
                logger.info(f"📊 Context used: {data['context_used']}")
                logger.info(f"📊 Sources: {len(data['sources'])}")
                logger.info(f"⏱️ Response time: {data['response_time_ms']}ms")
                
                # Show sources
                if data['sources']:
                    logger.info("📚 Sources found:")
                    for i, source in enumerate(data['sources']):
                        logger.info(f"  {i+1}. {source['filename']} (Score: {source['relevance_score']:.4f})")
                        logger.info(f"     Content: {source['content'][:100]}...")
                
                if data['context_used'] > 0:
                    logger.info("🎉 SUCCESS: Context retrieval is working!")
                    return True
                else:
                    logger.warning("⚠️ No context retrieved")
                    return False
            else:
                logger.error(f"❌ Chat test failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error testing chat: {e}")
            return False
    
    def step6_test_multiple_questions(self):
        """Test multiple questions to verify consistency"""
        logger.info("🔄 Step 6: Testing multiple questions...")
        
        questions = [
            "Quel est le réseau auquel Exco ECA a rejoint en 2017?",
            "Quelle est la forme juridique d'Exco ECA?",
            "Dans quel pays est basé Exco ECA?"
        ]
        
        success_count = 0
        
        for i, question in enumerate(questions, 1):
            try:
                url = f"{self.api_base}/api/chat"
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                
                payload = {"message": question}
                
                logger.info(f"🔍 Question {i}: {question}")
                response = requests.post(url, headers=headers, json=payload, timeout=60)
                
                if response.status_code == 200:
                    data = response.json()
                    logger.info(f"✅ Response {i}: {data['message'][:100]}...")
                    logger.info(f"📊 Context used: {data['context_used']}")
                    
                    if data['context_used'] > 0:
                        success_count += 1
                else:
                    logger.error(f"❌ Question {i} failed: {response.status_code}")
                    
            except Exception as e:
                logger.error(f"❌ Error with question {i}: {e}")
        
        logger.info(f"📊 Multiple questions test: {success_count}/{len(questions)} successful")
        return success_count == len(questions)

def main():
    """Main test function"""
    logger.info("🚀 Testing Ultra-Simple Chat Implementation")
    logger.info("=" * 60)
    
    test = UltraSimpleTest()
    
    try:
        # Step 1: Start backend
        backend_process = test.step1_start_backend()
        if not backend_process:
            logger.error("❌ Failed to start backend")
            return
        
        try:
            # Step 2: Test health
            if not test.step2_test_health():
                logger.error("❌ Health check failed")
                return
            
            # Step 3: Test without auth
            if not test.step3_test_without_auth():
                logger.error("❌ Test endpoint failed")
                return
            
            # Step 4: Upload document
            if not test.step4_upload_document():
                logger.error("❌ Document upload failed")
                return
            
            # Step 5: Test chat
            if not test.step5_test_chat():
                logger.error("❌ Chat test failed")
                return
            
            # Step 6: Test multiple questions
            if test.step6_test_multiple_questions():
                logger.info("🎉 ALL TESTS PASSED!")
                logger.info("✨ Ultra-simple architecture is working perfectly!")
                logger.info("🌐 API running at: http://localhost:4000")
                logger.info("📚 API docs at: http://localhost:4000/docs")
                
                # Keep backend running
                logger.info("✨ Tests complete! Backend is running...")
                logger.info("Press Ctrl+C to stop")
                
                try:
                    backend_process.wait()
                except KeyboardInterrupt:
                    logger.info("🛑 Stopping backend...")
                    backend_process.terminate()
            else:
                logger.error("❌ Multiple questions test failed")
                backend_process.terminate()
                
        except KeyboardInterrupt:
            logger.info("🛑 Tests interrupted")
            backend_process.terminate()
            
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")

if __name__ == "__main__":
    main()
