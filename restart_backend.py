#!/usr/bin/env python3
"""
Script to restart the backend server cleanly on port 4000
"""
import subprocess
import time
import sys
import os

def kill_processes_on_port(port):
    """Kill all processes using the specified port"""
    try:
        # Find processes using the port
        result = subprocess.run(
            f'netstat -ano | findstr :{port}',
            shell=True,
            capture_output=True,
            text=True
        )
        
        if result.stdout:
            lines = result.stdout.strip().split('\n')
            pids = set()
            
            for line in lines:
                parts = line.split()
                if len(parts) >= 5 and 'LISTENING' in line:
                    pid = parts[-1]
                    pids.add(pid)
            
            # Kill each PID
            for pid in pids:
                try:
                    subprocess.run(f'taskkill /F /PID {pid}', shell=True, check=False)
                    print(f"Killed process {pid}")
                except:
                    pass
                    
        print(f"Cleaned up processes on port {port}")
        
    except Exception as e:
        print(f"Error cleaning up port {port}: {e}")

def start_backend():
    """Start the backend server"""
    try:
        print("Starting backend server...")
        
        # Change to the project directory
        os.chdir(r'D:\ONEDRIVE\APPS\ChatBotsSaas')
        
        # Start the server
        subprocess.run([
            'python', '-m', 'uvicorn', 
            'app.main:app', 
            '--host', '0.0.0.0', 
            '--port', '4000', 
            '--reload'
        ])
        
    except KeyboardInterrupt:
        print("\nServer stopped by user")
    except Exception as e:
        print(f"Error starting server: {e}")

if __name__ == "__main__":
    print("🔧 Restarting Backend Server")
    print("=" * 40)
    
    # Kill existing processes
    kill_processes_on_port(4000)
    
    # Wait a moment
    time.sleep(2)
    
    # Start the backend
    start_backend()
