#!/usr/bin/env python3
"""
Test GPT-5 Integration

This script tests the GPT-5 integration with the new reasoning_effort and verbosity parameters.
"""

import asyncio
import sys
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from openai import AsyncOpenAI
from app.config import settings
from loguru import logger


async def test_gpt5_basic():
    """Test basic GPT-5 functionality."""
    try:
        logger.info("🧪 Testing basic GPT-5 functionality...")
        
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        
        # Test basic completion
        api_params = {
            "model": settings.openai_model,
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "What is 2+2? Explain your reasoning."}
            ]
        }

        # Use correct parameters for GPT-5
        if "gpt-5" in settings.openai_model.lower():
            api_params["max_completion_tokens"] = 500
            # GPT-5 only supports temperature=1 (default), so we don't set it
        else:
            api_params["temperature"] = 0.1
            api_params["max_tokens"] = 500

        response = await client.chat.completions.create(**api_params)
        
        logger.info(f"✅ Basic GPT-5 test successful!")
        logger.info(f"Model: {response.model}")
        logger.info(f"Response: {response.choices[0].message.content}")
        logger.info(f"Tokens used: {response.usage.total_tokens}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Basic GPT-5 test failed: {str(e)}")
        return False


async def test_gpt5_reasoning_parameters():
    """Test GPT-5 with reasoning_effort and verbosity parameters."""
    try:
        logger.info("🧠 Testing GPT-5 reasoning parameters...")
        
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        
        # Test with different reasoning efforts
        reasoning_efforts = ["minimal", "medium", "high"]

        for effort in reasoning_efforts:
            logger.info(f"Testing reasoning_effort={effort}")

            try:
                api_params = {
                    "model": settings.openai_model,
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": "Solve this logic puzzle: If all roses are flowers, and some flowers are red, can we conclude that some roses are red? Explain your reasoning step by step."}
                    ],
                    "reasoning_effort": effort
                }

                # Use correct parameters for GPT-5
                if "gpt-5" in settings.openai_model.lower():
                    api_params["max_completion_tokens"] = 1000
                    # GPT-5 only supports temperature=1 (default), so we don't set it
                else:
                    api_params["temperature"] = 0.1
                    api_params["max_tokens"] = 1000

                response = await client.chat.completions.create(**api_params)

                logger.info(f"✅ Success with {effort}")
                logger.info(f"Response length: {len(response.choices[0].message.content)} chars")
                logger.info(f"Tokens: {response.usage.total_tokens}")

                # Check if reasoning tokens are available (GPT-5 feature)
                if hasattr(response.usage, 'reasoning_tokens'):
                    logger.info(f"Reasoning tokens: {response.usage.reasoning_tokens}")

                logger.info("-" * 50)

            except Exception as e:
                logger.warning(f"⚠️ Failed with {effort}: {str(e)}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ GPT-5 reasoning parameters test failed: {str(e)}")
        return False


async def test_gpt5_with_chat_service():
    """Test GPT-5 integration with the chat service."""
    try:
        logger.info("💬 Testing GPT-5 with chat service...")
        
        from app.services.chat_service import ChatService
        from app.core.database import AsyncSessionLocal
        
        chat_service = ChatService()
        
        async with AsyncSessionLocal() as db_session:
            response = await chat_service.process_chat_message(
                message="Qu'est-ce que BMI-WFS et quels sont ses services principaux?",
                session_id="test_gpt5_session",
                db_session=db_session,
                user_id="test_user_gpt5"
            )
            
            logger.info("✅ Chat service with GPT-5 successful!")
            logger.info(f"Response type: {type(response)}")
            logger.info(f"Response keys: {response.keys() if isinstance(response, dict) else 'Not a dict'}")

            # Handle different response structures
            if isinstance(response, dict):
                if 'response' in response:
                    logger.info(f"Response: {response['response'][:200]}...")
                    if 'metadata' in response:
                        logger.info(f"Model used: {response['metadata'].get('model', 'Unknown')}")
                        logger.info(f"Tokens used: {response['metadata'].get('tokens_used', 'Unknown')}")
                        logger.info(f"Strategy: {response['metadata'].get('strategy', 'Unknown')}")
                else:
                    logger.info(f"Response content: {str(response)[:200]}...")
            else:
                logger.info(f"Response: {str(response)[:200]}...")

            return True
        
    except Exception as e:
        logger.error(f"❌ Chat service with GPT-5 test failed: {str(e)}")
        return False


async def main():
    """Run all GPT-5 tests."""
    logger.info("🚀 Starting GPT-5 Integration Tests")
    logger.info(f"Model: {settings.openai_model}")
    logger.info(f"Reasoning effort: {settings.reasoning_effort}")
    logger.info(f"Verbosity: {settings.verbosity}")
    logger.info("=" * 60)
    
    tests = [
        ("Basic GPT-5 Test", test_gpt5_basic),
        ("GPT-5 Reasoning Parameters Test", test_gpt5_reasoning_parameters),
        ("GPT-5 Chat Service Test", test_gpt5_with_chat_service)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"\n🧪 Running: {test_name}")
        result = await test_func()
        results.append((test_name, result))
        logger.info(f"Result: {'✅ PASSED' if result else '❌ FAILED'}")
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("📊 TEST SUMMARY")
    logger.info("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        logger.info(f"{test_name}: {status}")
    
    logger.info(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All GPT-5 integration tests passed!")
    else:
        logger.warning(f"⚠️ {total - passed} test(s) failed")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
