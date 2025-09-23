#!/usr/bin/env python3
"""
Compare direct service call vs API call with same session ID.
"""

import asyncio
import sys
import os
import requests
import json

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.services.chat_service import ChatService
from app.core.database import get_db

async def test_direct_service():
    """Test direct service call."""
    
    print("🔍 Testing direct service call...")
    
    message = "talk to me about ECA"
    session_id = "test_comparison_123"
    tenant_id = "a16f0313-4b24-4016-a75b-326207569a02"
    
    try:
        # Initialize chat service
        chat_service = ChatService()
        
        async for db_session in get_db():
            # Process chat message directly
            response_data = await chat_service.process_chat_message(
                message=message,
                session_id=session_id,
                db_session=db_session,
                user_id=None,
                keywords_filter=None,
                use_history=True,
                max_context_chunks=5,
                tenant_id=tenant_id
            )
            
            print(f"✅ Direct service - Context used: {response_data.get('context_used', 0)}")
            print(f"✅ Direct service - Sources: {len(response_data.get('sources', []))}")
            return response_data.get('context_used', 0) > 0
            
    except Exception as e:
        print(f"❌ Direct service error: {e}")
        return False

def test_api_call():
    """Test API call with same session ID."""
    
    print("🔍 Testing API call...")
    
    payload = {
        "message": "talk to me about ECA",
        "session_id": "test_comparison_123",  # Same session ID
        "tenant_id": "a16f0313-4b24-4016-a75b-326207569a02",
        "use_history": True,
        "max_context_chunks": 5
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.post(
            "http://localhost:4000/api/chat",
            json=payload,
            headers=headers,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ API call - Context used: {result.get('context_used', 0)}")
            print(f"✅ API call - Sources: {len(result.get('sources', []))}")
            return result.get('context_used', 0) > 0
        else:
            print(f"❌ API call error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ API call error: {e}")
        return False

async def main():
    """Run comparison test."""
    
    print("🧪 Comparing direct service vs API call...")
    print("📊 Using same session ID: test_comparison_123")
    
    # Test direct service
    direct_success = await test_direct_service()
    
    print("\n" + "="*50 + "\n")
    
    # Test API call
    api_success = test_api_call()
    
    print("\n" + "="*50 + "\n")
    
    # Summary
    print("📊 COMPARISON RESULTS:")
    print(f"   Direct service: {'✅ SUCCESS' if direct_success else '❌ FAILED'}")
    print(f"   API call: {'✅ SUCCESS' if api_success else '❌ FAILED'}")
    
    if direct_success and not api_success:
        print("\n🔍 ISSUE IDENTIFIED: Direct service works but API doesn't")
        print("   This suggests the issue is in the API endpoint handling")
    elif direct_success and api_success:
        print("\n🎉 BOTH WORKING: Issue might be session-specific")
    else:
        print("\n❌ BOTH FAILED: Issue might be deeper")

if __name__ == "__main__":
    asyncio.run(main())
