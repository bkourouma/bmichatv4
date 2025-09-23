#!/usr/bin/env python3
"""
Simple script to start the backend server
"""

import subprocess
import sys
import os

def start_backend():
    """Start the backend server"""
    try:
        print("🚀 Starting BMI Chat Backend...")
        
        # Change to the project directory
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        
        # Start uvicorn
        cmd = [
            sys.executable, "-m", "uvicorn",
            "app.main:app",
            "--host", "127.0.0.1",
            "--port", "3006",
            "--reload"
        ]
        
        print(f"Running command: {' '.join(cmd)}")
        
        # Start the process
        process = subprocess.Popen(cmd)
        
        print(f"✅ Backend started with PID: {process.pid}")
        print("🌐 Backend available at: http://localhost:3006")
        print("📚 API docs at: http://localhost:3006/docs")
        
        # Wait for the process
        process.wait()
        
    except KeyboardInterrupt:
        print("\n🛑 Shutting down backend...")
        if 'process' in locals():
            process.terminate()
    except Exception as e:
        print(f"❌ Error starting backend: {e}")
        sys.exit(1)

if __name__ == "__main__":
    start_backend()
