#!/usr/bin/env python3
"""
Setup script for the new PostgreSQL + pgvector architecture
"""

import asyncio
import subprocess
import time
import requests
import os
import sys
from pathlib import Path
from loguru import logger

class NewArchitectureSetup:
    def __init__(self):
        self.project_root = Path(__file__).parent
        
    def step1_start_postgresql(self):
        """Step 1: Start PostgreSQL with pgvector"""
        logger.info("🐘 Step 1: Starting PostgreSQL with pgvector...")
        
        try:
            # Stop any existing containers
            subprocess.run(["docker", "stop", "bmichat-postgres"], capture_output=True)
            subprocess.run(["docker", "rm", "bmichat-postgres"], capture_output=True)
            
            # Start new container
            cmd = [
                "docker", "run", "-d",
                "--name", "bmichat-postgres",
                "-e", "POSTGRES_DB=bmichat",
                "-e", "POSTGRES_USER=bmichat", 
                "-e", "POSTGRES_PASSWORD=bmichat123",
                "-p", "5433:5432",
                "-v", f"{self.project_root}/init.sql:/docker-entrypoint-initdb.d/init.sql",
                "pgvector/pgvector:pg15"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info("✅ PostgreSQL container started")
                
                # Wait for database to be ready
                logger.info("⏳ Waiting for database to be ready...")
                for i in range(30):
                    try:
                        test_cmd = [
                            "docker", "exec", "bmichat-postgres",
                            "pg_isready", "-U", "bmichat", "-d", "bmichat"
                        ]
                        test_result = subprocess.run(test_cmd, capture_output=True)
                        if test_result.returncode == 0:
                            logger.info("✅ Database is ready")
                            return True
                    except:
                        pass
                    
                    time.sleep(2)
                    logger.info(f"⏳ Still waiting... ({i+1}/30)")
                
                logger.error("❌ Database failed to start within timeout")
                return False
            else:
                logger.error(f"❌ Failed to start PostgreSQL: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error starting PostgreSQL: {e}")
            return False
    
    def step2_install_dependencies(self):
        """Step 2: Install required Python dependencies"""
        logger.info("📦 Step 2: Installing dependencies...")
        
        try:
            # Install required packages
            packages = [
                "asyncpg",
                "pgvector",
                "PyPDF2"
            ]
            
            for package in packages:
                logger.info(f"Installing {package}...")
                result = subprocess.run([
                    sys.executable, "-m", "pip", "install", package
                ], capture_output=True, text=True)
                
                if result.returncode == 0:
                    logger.info(f"✅ {package} installed")
                else:
                    logger.warning(f"⚠️ {package} installation warning: {result.stderr}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error installing dependencies: {e}")
            return False
    
    def step3_start_new_backend(self):
        """Step 3: Start the new simplified backend"""
        logger.info("🚀 Step 3: Starting new backend...")
        
        try:
            # Set environment variables
            os.environ["DATABASE_URL"] = "postgresql://bmichat:bmichat123@localhost:5433/bmichat"
            
            # Start the new backend
            cmd = [
                sys.executable, "-m", "uvicorn",
                "app.simple_main:app",
                "--host", "127.0.0.1",
                "--port", "3007",
                "--reload"
            ]
            
            logger.info("Starting new backend on port 3007...")
            process = subprocess.Popen(cmd, cwd=self.project_root)
            
            # Wait for backend to start
            logger.info("⏳ Waiting for backend to start...")
            for i in range(15):
                try:
                    response = requests.get("http://localhost:3007/health", timeout=2)
                    if response.status_code == 200:
                        logger.info("✅ New backend is running")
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
    
    async def step4_upload_exco_document(self):
        """Step 4: Upload the Exco ECA document"""
        logger.info("📄 Step 4: Uploading Exco ECA document...")
        
        # Check if document exists
        doc_path = Path("docs/Exco ECA – Présentation Générale et Analyse Approfondie.pdf")
        if not doc_path.exists():
            logger.error(f"❌ Document not found: {doc_path}")
            return False
        
        try:
            # API key for Exco ECA tenant (from init.sql)
            api_key = "bmi_exco_1da7afba867f4c2b9e3d5f8a2c4e6b8d"
            
            url = "http://localhost:3007/api/documents"
            headers = {"Authorization": f"Bearer {api_key}"}
            
            with open(doc_path, 'rb') as f:
                files = {"file": (doc_path.name, f, "application/pdf")}
                
                logger.info(f"📤 Uploading {doc_path.name}...")
                response = requests.post(url, headers=headers, files=files, timeout=120)
            
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Document uploaded successfully!")
                logger.info(f"📊 Document ID: {data['document_id']}")
                logger.info(f"📊 Chunks created: {data['chunks_created']}")
                return True
            else:
                logger.error(f"❌ Upload failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error uploading document: {e}")
            return False
    
    async def step5_test_chat(self):
        """Step 5: Test the chat functionality"""
        logger.info("💬 Step 5: Testing chat functionality...")
        
        try:
            # API key for Exco ECA tenant
            api_key = "bmi_exco_1da7afba867f4c2b9e3d5f8a2c4e6b8d"
            
            url = "http://localhost:3007/api/chat"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            
            # Test question about Exco ECA
            payload = {
                "message": "Quand a été fondé Exco ECA et où est-il basé?",
                "use_history": True,
                "max_context_chunks": 5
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

async def main():
    """Main setup function"""
    logger.info("🚀 Setting up new PostgreSQL + pgvector architecture...")
    
    setup = NewArchitectureSetup()
    
    try:
        # Step 1: Start PostgreSQL
        if not setup.step1_start_postgresql():
            logger.error("❌ Failed to start PostgreSQL")
            return
        
        # Step 2: Install dependencies
        if not setup.step2_install_dependencies():
            logger.error("❌ Failed to install dependencies")
            return
        
        # Step 3: Start new backend
        backend_process = setup.step3_start_new_backend()
        if not backend_process:
            logger.error("❌ Failed to start backend")
            return
        
        try:
            # Step 4: Upload document
            if not await setup.step4_upload_exco_document():
                logger.error("❌ Failed to upload document")
                return
            
            # Step 5: Test chat
            if await setup.step5_test_chat():
                logger.info("🎉 New architecture setup completed successfully!")
                logger.info("🌐 New backend running at: http://localhost:3007")
                logger.info("📚 API docs at: http://localhost:3007/docs")
                logger.info("🐘 PostgreSQL running on port 5433")
                
                # Keep backend running
                logger.info("✨ Setup complete! Backend is running...")
                logger.info("Press Ctrl+C to stop")
                
                try:
                    backend_process.wait()
                except KeyboardInterrupt:
                    logger.info("🛑 Stopping backend...")
                    backend_process.terminate()
            else:
                logger.error("❌ Chat test failed")
                backend_process.terminate()
                
        except KeyboardInterrupt:
            logger.info("🛑 Setup interrupted")
            backend_process.terminate()
            
    except Exception as e:
        logger.error(f"❌ Setup failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
