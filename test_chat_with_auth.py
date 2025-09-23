#!/usr/bin/env python3
"""
Test chat API with proper authentication
"""

import asyncio
import sys
import requests
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

from app.core.database import get_db
from app.models import Tenant
from sqlalchemy import select
from loguru import logger

async def test_chat_with_auth():
    """Test chat API with proper tenant authentication"""
    
    # Get Exco tenant
    async for db in get_db():
        try:
            result = await db.execute(
                select(Tenant).where(Tenant.name.ilike('%exco%'))
            )
            tenant = result.scalar_one_or_none()
            
            if not tenant:
                logger.error("❌ Exco tenant not found")
                return False
            
            logger.info(f"✅ Found tenant: {tenant.name} (ID: {tenant.id})")
            logger.info(f"🔑 API Key: {tenant.api_key[:20]}...")
            
            # Test question about Exco ECA
            test_question = "Quand a été fondé Exco ECA et où est-il basé?"
            
            url = "http://localhost:3006/api/chat"
            payload = {
                "message": test_question,
                "tenant_id": tenant.id,
                "use_history": True,
                "max_context_chunks": 5
            }
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {tenant.api_key}"
            }
            
            logger.info(f"🔍 Testing question: {test_question}")
            logger.info(f"🌐 URL: {url}")
            logger.info(f"📦 Payload: {payload}")
            
            response = requests.post(url, json=payload, headers=headers, timeout=60)
            
            logger.info(f"📊 Response Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Chat API test successful!")
                logger.info(f"📝 Response: {data['message']}")
                logger.info(f"📊 Sources found: {len(data['sources'])}")
                logger.info(f"📊 Context used: {data['context_used']}")
                logger.info(f"⏱️ Response time: {data['response_time_ms']}ms")
                
                # Show sources if any
                if data['sources']:
                    logger.info("📚 Sources:")
                    for i, source in enumerate(data['sources']):
                        logger.info(f"  {i+1}. {source.get('filename', 'Unknown')} (Score: {source.get('relevance_score', 'N/A')})")
                
                if data['context_used'] > 0:
                    logger.info("🎉 SUCCESS: Context retrieval is working!")
                    await db.close()
                    return True
                else:
                    logger.warning("⚠️ No context retrieved - there may be an issue")
                    await db.close()
                    return False
            else:
                logger.error(f"❌ Chat API error: {response.status_code}")
                logger.error(f"Response: {response.text}")
                await db.close()
                return False
                
        except Exception as e:
            logger.error(f"❌ Error testing chat API: {e}")
            await db.close()
            return False
        break

if __name__ == "__main__":
    result = asyncio.run(test_chat_with_auth())
    if result:
        print("🎉 Chat test PASSED!")
    else:
        print("❌ Chat test FAILED!")
        sys.exit(1)
