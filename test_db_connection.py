#!/usr/bin/env python3
"""
Test database connection
"""

import asyncio
import asyncpg
import os
from loguru import logger

async def test_connection():
    """Test PostgreSQL connection"""
    
    database_url = "postgresql://postgres:@localhost:5432/postgres"
    
    try:
        logger.info(f"🔍 Testing connection to: {database_url}")
        
        # Test direct connection
        conn = await asyncpg.connect(database_url)
        
        # Test query
        result = await conn.fetchval("SELECT 1")
        logger.info(f"✅ Direct connection test: {result}")
        
        # Test pgvector extension
        result = await conn.fetchval("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        logger.info(f"✅ pgvector extension: {result}")
        
        # Test tables
        tables = await conn.fetch("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        
        logger.info(f"✅ Tables found: {[row['table_name'] for row in tables]}")
        
        # Test tenant
        tenant = await conn.fetchrow("SELECT * FROM tenants WHERE slug = 'exco-eca'")
        if tenant:
            logger.info(f"✅ Exco tenant found: {tenant['name']}")
        else:
            logger.warning("⚠️ Exco tenant not found")
        
        await conn.close()
        
        # Test connection pool
        logger.info("🔍 Testing connection pool...")
        pool = await asyncpg.create_pool(
            database_url,
            min_size=1,
            max_size=2,
            command_timeout=30
        )
        
        async with pool.acquire() as conn:
            result = await conn.fetchval("SELECT 2")
            logger.info(f"✅ Pool connection test: {result}")
        
        await pool.close()
        logger.info("✅ All database tests passed!")
        
    except Exception as e:
        logger.error(f"❌ Database test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_connection())
