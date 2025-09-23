#!/usr/bin/env python3
"""
BMI Chat Application - Multi-Tenant Migration Script

This script migrates the existing single-tenant database to a multi-tenant structure.
It creates the tenant table, adds tenant_id columns to existing tables, and migrates
existing data to a default tenant.

IMPORTANT: This script should be run BEFORE deploying the multi-tenant version.
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta
from uuid import uuid4

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import settings
from app.core.database import AsyncSessionLocal, async_engine
from app.models.tenant import Tenant, TenantStatus, TenantPlan
from loguru import logger
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class MultiTenantMigration:
    """
    Multi-tenant migration manager.
    
    Handles the migration from single-tenant to multi-tenant database structure.
    """
    
    def __init__(self):
        self.default_tenant_id = str(uuid4())
        self.default_tenant_slug = "default"
        self.default_tenant_name = "Default Organization"
        
    async def run_migration(self) -> None:
        """
        Run the complete multi-tenant migration.
        """
        try:
            logger.info("🚀 Starting multi-tenant migration...")
            
            async with AsyncSessionLocal() as session:
                # Step 1: Create tenant table
                await self._create_tenant_table(session)
                
                # Step 2: Create default tenant
                await self._create_default_tenant(session)
                
                # Step 3: Add tenant_id columns to existing tables
                await self._add_tenant_columns(session)
                
                # Step 4: Migrate existing data
                await self._migrate_existing_data(session)
                
                # Step 5: Create indexes for performance
                await self._create_indexes(session)
                
                # Step 6: Verify migration
                await self._verify_migration(session)
                
            logger.info("✅ Multi-tenant migration completed successfully!")
            
        except Exception as e:
            logger.error(f"❌ Migration failed: {str(e)}")
            raise
    
    async def _create_tenant_table(self, session: AsyncSession) -> None:
        """Create the tenant table."""
        logger.info("📋 Creating tenant table...")
        
        # Import models to ensure table creation
        from app.models.tenant import Tenant
        
        # Create tenant table
        async with async_engine.begin() as conn:
            await conn.run_sync(Tenant.metadata.create_all, checkfirst=True)
        
        logger.info("✅ Tenant table created")
    
    async def _create_default_tenant(self, session: AsyncSession) -> None:
        """Create the default tenant for existing data."""
        logger.info("🏢 Creating default tenant...")
        
        # Check if default tenant already exists
        result = await session.execute(
            text("SELECT id FROM tenants WHERE slug = :slug"),
            {"slug": self.default_tenant_slug}
        )
        existing = result.fetchone()
        
        if existing:
            self.default_tenant_id = existing[0]
            logger.info(f"✅ Default tenant already exists: {self.default_tenant_id}")
            return
        
        # Generate API key
        import secrets
        import string
        alphabet = string.ascii_letters + string.digits
        api_key = "bmi_" + "".join(secrets.choice(alphabet) for _ in range(32))
        
        # Create default tenant
        default_tenant = Tenant(
            id=self.default_tenant_id,
            name=self.default_tenant_name,
            slug=self.default_tenant_slug,
            description="Default tenant for migrated data",
            contact_email="admin@bmi.com",
            contact_name="BMI Administrator",
            status=TenantStatus.ACTIVE,
            plan=TenantPlan.ENTERPRISE,
            api_key=api_key,
            trial_ends_at=datetime.utcnow() + timedelta(days=365),  # 1 year trial
            max_documents=10000,
            max_users=100000,
            max_storage_mb=100000,  # 100GB
            is_trial=False,
            is_active=True
        )
        
        session.add(default_tenant)
        await session.commit()
        
        logger.info(f"✅ Created default tenant: {self.default_tenant_id}")
        logger.info(f"🔑 Default tenant API key: {api_key}")
    
    async def _add_tenant_columns(self, session: AsyncSession) -> None:
        """Add tenant_id columns to existing tables."""
        logger.info("🔧 Adding tenant_id columns to existing tables...")
        
        tables_to_update = [
            "users",
            "documents", 
            "document_chunks",
            "chat_sessions",
            "chat_messages"
        ]
        
        for table in tables_to_update:
            try:
                # Check if column already exists
                result = await session.execute(
                    text(f"PRAGMA table_info({table})")
                )
                columns = [row[1] for row in result.fetchall()]
                
                if "tenant_id" not in columns:
                    # Add tenant_id column
                    await session.execute(
                        text(f"ALTER TABLE {table} ADD COLUMN tenant_id TEXT")
                    )
                    logger.info(f"  ✅ Added tenant_id column to {table}")
                else:
                    logger.info(f"  ⏭️ tenant_id column already exists in {table}")
                    
            except Exception as e:
                logger.error(f"  ❌ Failed to add tenant_id to {table}: {str(e)}")
                raise
        
        await session.commit()
        logger.info("✅ Tenant columns added")
    
    async def _migrate_existing_data(self, session: AsyncSession) -> None:
        """Migrate existing data to the default tenant."""
        logger.info("📦 Migrating existing data to default tenant...")
        
        tables_to_migrate = [
            "users",
            "documents",
            "document_chunks", 
            "chat_sessions",
            "chat_messages"
        ]
        
        for table in tables_to_migrate:
            try:
                # Update all records without tenant_id
                result = await session.execute(
                    text(f"""
                        UPDATE {table} 
                        SET tenant_id = :tenant_id 
                        WHERE tenant_id IS NULL
                    """),
                    {"tenant_id": self.default_tenant_id}
                )
                
                updated_count = result.rowcount
                logger.info(f"  ✅ Migrated {updated_count} records in {table}")
                
            except Exception as e:
                logger.error(f"  ❌ Failed to migrate {table}: {str(e)}")
                raise
        
        await session.commit()
        logger.info("✅ Data migration completed")
    
    async def _create_indexes(self, session: AsyncSession) -> None:
        """Create indexes for tenant_id columns for performance."""
        logger.info("🚀 Creating tenant_id indexes...")
        
        indexes = [
            ("idx_users_tenant_id", "users", "tenant_id"),
            ("idx_documents_tenant_id", "documents", "tenant_id"),
            ("idx_document_chunks_tenant_id", "document_chunks", "tenant_id"),
            ("idx_chat_sessions_tenant_id", "chat_sessions", "tenant_id"),
            ("idx_chat_messages_session_id", "chat_messages", "session_id"),
        ]
        
        for index_name, table, column in indexes:
            try:
                await session.execute(
                    text(f"CREATE INDEX IF NOT EXISTS {index_name} ON {table}({column})")
                )
                logger.info(f"  ✅ Created index {index_name}")
                
            except Exception as e:
                logger.warning(f"  ⚠️ Failed to create index {index_name}: {str(e)}")
        
        await session.commit()
        logger.info("✅ Indexes created")
    
    async def _verify_migration(self, session: AsyncSession) -> None:
        """Verify the migration was successful."""
        logger.info("🔍 Verifying migration...")
        
        # Check tenant table
        result = await session.execute(text("SELECT COUNT(*) FROM tenants"))
        tenant_count = result.scalar()
        logger.info(f"  📊 Tenants: {tenant_count}")
        
        # Check data migration
        tables_to_check = ["users", "documents", "chat_sessions"]
        
        for table in tables_to_check:
            # Count total records
            result = await session.execute(text(f"SELECT COUNT(*) FROM {table}"))
            total_count = result.scalar()
            
            # Count records with tenant_id
            result = await session.execute(
                text(f"SELECT COUNT(*) FROM {table} WHERE tenant_id IS NOT NULL")
            )
            migrated_count = result.scalar()
            
            logger.info(f"  📊 {table}: {migrated_count}/{total_count} migrated")
            
            if migrated_count != total_count:
                raise Exception(f"Migration incomplete for {table}: {migrated_count}/{total_count}")
        
        logger.info("✅ Migration verification passed")


async def main():
    """Main migration function."""
    try:
        logger.info("🚀 BMI Chat Multi-Tenant Migration")
        logger.info(f"Database: {settings.db_sqlite_path}")
        
        # Create backup recommendation
        db_path = Path(settings.db_sqlite_path)
        if db_path.exists():
            backup_path = db_path.with_suffix(f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
            logger.warning(f"⚠️ IMPORTANT: Create a backup before migration:")
            logger.warning(f"   cp {db_path} {backup_path}")
            
            # Ask for confirmation
            response = input("\nHave you created a backup? (yes/no): ").lower().strip()
            if response not in ["yes", "y"]:
                logger.error("❌ Migration cancelled. Please create a backup first.")
                sys.exit(1)
        
        # Run migration
        migration = MultiTenantMigration()
        await migration.run_migration()
        
        logger.info("🎉 Migration completed successfully!")
        logger.info("📝 Next steps:")
        logger.info("   1. Update your application configuration")
        logger.info("   2. Deploy the multi-tenant version")
        logger.info("   3. Test with the default tenant API key")
        
    except Exception as e:
        logger.error(f"❌ Migration failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
