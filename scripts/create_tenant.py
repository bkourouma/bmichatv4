#!/usr/bin/env python3
"""
BMI Chat Application - Create Tenant Script

This script creates a new tenant in the multi-tenant BMI Chat system.
It generates API keys and sets up the tenant configuration.
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta
from uuid import uuid4
import argparse

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import settings
from app.core.database import AsyncSessionLocal
from app.models.tenant import Tenant, TenantStatus, TenantPlan
from app.services.tenant_service import tenant_service
from loguru import logger


async def create_tenant(
    name: str,
    contact_email: str,
    slug: str = None,
    contact_name: str = None,
    plan: str = "free",
    trial_days: int = 30,
    max_documents: int = None,
    max_users: int = None,
    max_storage_mb: int = None
) -> None:
    """
    Create a new tenant.
    
    Args:
        name: Organization name
        contact_email: Contact email
        slug: URL-friendly identifier (auto-generated if not provided)
        contact_name: Contact person name
        plan: Subscription plan (free, basic, professional, enterprise)
        trial_days: Trial period in days
        max_documents: Maximum documents (plan default if not specified)
        max_users: Maximum users (plan default if not specified)
        max_storage_mb: Maximum storage in MB (plan default if not specified)
    """
    try:
        logger.info(f"🏢 Creating tenant: {name}")
        
        # Convert plan string to enum
        plan_mapping = {
            "free": TenantPlan.FREE,
            "basic": TenantPlan.BASIC,
            "professional": TenantPlan.PROFESSIONAL,
            "enterprise": TenantPlan.ENTERPRISE
        }
        
        tenant_plan = plan_mapping.get(plan.lower(), TenantPlan.FREE)
        
        # Set default limits based on plan
        plan_limits = {
            TenantPlan.FREE: {"documents": 10, "users": 100, "storage": 100},
            TenantPlan.BASIC: {"documents": 100, "users": 1000, "storage": 1000},
            TenantPlan.PROFESSIONAL: {"documents": 1000, "users": 10000, "storage": 10000},
            TenantPlan.ENTERPRISE: {"documents": 10000, "users": 100000, "storage": 100000}
        }
        
        limits = plan_limits[tenant_plan]
        max_documents = max_documents or limits["documents"]
        max_users = max_users or limits["users"]
        max_storage_mb = max_storage_mb or limits["storage"]
        
        async with AsyncSessionLocal() as session:
            # Create tenant
            tenant = await tenant_service.create_tenant(
                name=name,
                contact_email=contact_email,
                db_session=session,
                slug=slug,
                contact_name=contact_name,
                plan=tenant_plan,
                trial_days=trial_days
            )
            
            # Update limits if specified
            if max_documents != limits["documents"] or max_users != limits["users"] or max_storage_mb != limits["storage"]:
                tenant.max_documents = max_documents
                tenant.max_users = max_users
                tenant.max_storage_mb = max_storage_mb
                await session.commit()
                await session.refresh(tenant)
            
            # Display tenant information
            logger.info("✅ Tenant created successfully!")
            logger.info("=" * 50)
            logger.info(f"Tenant ID: {tenant.id}")
            logger.info(f"Name: {tenant.name}")
            logger.info(f"Slug: {tenant.slug}")
            logger.info(f"Contact Email: {tenant.contact_email}")
            logger.info(f"Contact Name: {tenant.contact_name or 'Not specified'}")
            logger.info(f"Plan: {tenant.plan}")
            logger.info(f"Status: {tenant.status}")
            logger.info(f"Trial Ends: {tenant.trial_ends_at.strftime('%Y-%m-%d %H:%M:%S') if tenant.trial_ends_at else 'N/A'}")
            logger.info("=" * 50)
            logger.info("🔑 API KEY (SAVE THIS SECURELY):")
            logger.info(f"   {tenant.api_key}")
            logger.info("=" * 50)
            logger.info("📊 Limits:")
            logger.info(f"   Documents: {tenant.max_documents}")
            logger.info(f"   Users: {tenant.max_users}")
            logger.info(f"   Storage: {tenant.max_storage_mb} MB")
            logger.info("=" * 50)
            logger.info("🚀 Usage:")
            logger.info("   Add this to your API requests:")
            logger.info(f"   Authorization: Bearer {tenant.api_key}")
            logger.info("   OR")
            logger.info(f"   X-Tenant-API-Key: {tenant.api_key}")
            logger.info("=" * 50)
            
    except Exception as e:
        logger.error(f"❌ Failed to create tenant: {str(e)}")
        raise


async def list_tenants() -> None:
    """List all existing tenants."""
    try:
        logger.info("📋 Listing all tenants...")
        
        async with AsyncSessionLocal() as session:
            from sqlalchemy import select
            
            query = select(Tenant).order_by(Tenant.created_at)
            result = await session.execute(query)
            tenants = result.scalars().all()
            
            if not tenants:
                logger.info("No tenants found.")
                return
            
            logger.info(f"Found {len(tenants)} tenant(s):")
            logger.info("=" * 80)
            
            for tenant in tenants:
                logger.info(f"ID: {tenant.id}")
                logger.info(f"Name: {tenant.name}")
                logger.info(f"Slug: {tenant.slug}")
                logger.info(f"Email: {tenant.contact_email}")
                logger.info(f"Plan: {tenant.plan}")
                logger.info(f"Status: {tenant.status}")
                logger.info(f"Created: {tenant.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
                logger.info(f"API Key: {tenant.api_key[:20]}...")
                logger.info(f"Usage: {tenant.document_count}/{tenant.max_documents} docs, "
                          f"{tenant.user_count}/{tenant.max_users} users, "
                          f"{tenant.storage_used_mb}/{tenant.max_storage_mb} MB")
                logger.info("-" * 80)
                
    except Exception as e:
        logger.error(f"❌ Failed to list tenants: {str(e)}")
        raise


def main():
    """Main function with CLI interface."""
    parser = argparse.ArgumentParser(description="BMI Chat Tenant Management")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Create tenant command
    create_parser = subparsers.add_parser("create", help="Create a new tenant")
    create_parser.add_argument("--name", required=True, help="Organization name")
    create_parser.add_argument("--email", required=True, help="Contact email")
    create_parser.add_argument("--slug", help="URL-friendly identifier (auto-generated if not provided)")
    create_parser.add_argument("--contact-name", help="Contact person name")
    create_parser.add_argument("--plan", choices=["free", "basic", "professional", "enterprise"], 
                              default="free", help="Subscription plan")
    create_parser.add_argument("--trial-days", type=int, default=30, help="Trial period in days")
    create_parser.add_argument("--max-documents", type=int, help="Maximum documents")
    create_parser.add_argument("--max-users", type=int, help="Maximum users")
    create_parser.add_argument("--max-storage-mb", type=int, help="Maximum storage in MB")
    
    # List tenants command
    list_parser = subparsers.add_parser("list", help="List all tenants")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    if args.command == "create":
        asyncio.run(create_tenant(
            name=args.name,
            contact_email=args.email,
            slug=args.slug,
            contact_name=args.contact_name,
            plan=args.plan,
            trial_days=args.trial_days,
            max_documents=args.max_documents,
            max_users=args.max_users,
            max_storage_mb=args.max_storage_mb
        ))
    elif args.command == "list":
        asyncio.run(list_tenants())


if __name__ == "__main__":
    main()
