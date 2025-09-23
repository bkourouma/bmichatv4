"""
BMI Chat Application - Tenant Service

This module provides tenant management operations for multi-tenant support.
Handles tenant creation, authentication, and management.
"""

import secrets
import string
from typing import Optional, Dict, Any, List
from uuid import uuid4
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from loguru import logger

from app.models.tenant import Tenant, TenantStatus, TenantPlan
from app.core.exceptions import ValidationError, AuthenticationError


class TenantService:
    """
    Service for managing tenant operations.
    
    Handles tenant creation, authentication, validation, and management.
    """
    
    def __init__(self):
        pass
    
    async def create_tenant(
        self,
        name: str,
        contact_email: str,
        db_session: AsyncSession,
        slug: Optional[str] = None,
        contact_name: Optional[str] = None,
        plan: TenantPlan = TenantPlan.FREE,
        trial_days: int = 30
    ) -> Tenant:
        """
        Create a new tenant.
        
        Args:
            name: Tenant organization name
            contact_email: Contact email address
            db_session: Database session
            slug: URL-friendly identifier (auto-generated if not provided)
            contact_name: Contact person name
            plan: Subscription plan
            trial_days: Trial period in days
            
        Returns:
            Created tenant
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            logger.info(f"🏢 Creating new tenant: {name}")
            
            # Generate slug if not provided
            if not slug:
                slug = self._generate_slug(name)
            
            # Validate slug uniqueness
            await self._validate_slug_unique(slug, db_session)
            
            # Generate API key
            api_key = self._generate_api_key()
            
            # Calculate trial end date
            trial_ends_at = datetime.utcnow() + timedelta(days=trial_days)
            
            # Create tenant
            tenant = Tenant(
                id=str(uuid4()),
                name=name,
                slug=slug,
                contact_email=contact_email,
                contact_name=contact_name,
                status=TenantStatus.TRIAL,
                plan=plan,
                trial_ends_at=trial_ends_at,
                api_key=api_key,
                is_trial=True
            )
            
            db_session.add(tenant)
            await db_session.commit()
            await db_session.refresh(tenant)
            
            logger.info(f"✅ Created tenant: {tenant.name} (ID: {tenant.id})")
            return tenant
            
        except Exception as e:
            logger.error(f"❌ Failed to create tenant: {str(e)}")
            await db_session.rollback()
            raise ValidationError(f"Failed to create tenant: {str(e)}")
    
    async def get_tenant_by_api_key(
        self,
        api_key: str,
        db_session: AsyncSession
    ) -> Optional[Tenant]:
        """
        Get tenant by API key.
        
        Args:
            api_key: Tenant API key
            db_session: Database session
            
        Returns:
            Tenant if found, None otherwise
        """
        try:
            query = select(Tenant).where(
                and_(
                    Tenant.api_key == api_key,
                    Tenant.is_active == True
                )
            )
            result = await db_session.execute(query)
            tenant = result.scalar_one_or_none()
            
            if tenant:
                # Update last used timestamp
                tenant.api_key_last_used = datetime.utcnow()
                await db_session.commit()
                
            return tenant
            
        except Exception as e:
            logger.error(f"❌ Failed to get tenant by API key: {str(e)}")
            return None
    
    async def get_tenant_by_slug(
        self,
        slug: str,
        db_session: AsyncSession
    ) -> Optional[Tenant]:
        """
        Get tenant by slug.
        
        Args:
            slug: Tenant slug
            db_session: Database session
            
        Returns:
            Tenant if found, None otherwise
        """
        try:
            query = select(Tenant).where(
                and_(
                    Tenant.slug == slug,
                    Tenant.is_active == True
                )
            )
            result = await db_session.execute(query)
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"❌ Failed to get tenant by slug: {str(e)}")
            return None
    
    async def validate_tenant_access(
        self,
        tenant: Tenant
    ) -> bool:
        """
        Validate if tenant has access to the system.
        
        Args:
            tenant: Tenant to validate
            
        Returns:
            True if access is valid, False otherwise
        """
        if not tenant.is_active:
            return False
            
        if tenant.status == TenantStatus.SUSPENDED:
            return False
            
        # Check trial expiration
        if tenant.is_trial and tenant.trial_ends_at:
            if datetime.utcnow() > tenant.trial_ends_at:
                return False
                
        # Check subscription expiration
        if tenant.subscription_ends_at:
            if datetime.utcnow() > tenant.subscription_ends_at:
                return False
                
        return True
    
    async def check_tenant_limits(
        self,
        tenant: Tenant,
        operation: str,
        count: int = 1
    ) -> bool:
        """
        Check if tenant is within usage limits for an operation.
        
        Args:
            tenant: Tenant to check
            operation: Operation type ('documents', 'users', 'storage', 'messages')
            count: Number of items to add
            
        Returns:
            True if within limits, False otherwise
        """
        limits = tenant.is_within_limits()
        
        if operation == "documents":
            return tenant.document_count + count <= tenant.max_documents
        elif operation == "users":
            return tenant.user_count + count <= tenant.max_users
        elif operation == "storage":
            return tenant.storage_used_mb + count <= tenant.max_storage_mb
        elif operation == "messages":
            # No hard limit on messages, just track
            return True
            
        return limits.get("active", False)
    
    def _generate_slug(self, name: str) -> str:
        """
        Generate URL-friendly slug from name.
        
        Args:
            name: Organization name
            
        Returns:
            URL-friendly slug
        """
        # Convert to lowercase and replace spaces/special chars with hyphens
        slug = name.lower()
        slug = "".join(c if c.isalnum() else "-" for c in slug)
        slug = "-".join(filter(None, slug.split("-")))  # Remove empty parts
        
        # Limit length
        if len(slug) > 50:
            slug = slug[:50].rstrip("-")
            
        return slug
    
    def _generate_api_key(self) -> str:
        """
        Generate secure API key.
        
        Returns:
            Secure API key
        """
        # Generate 32-character API key
        alphabet = string.ascii_letters + string.digits
        return "bmi_" + "".join(secrets.choice(alphabet) for _ in range(32))
    
    async def _validate_slug_unique(
        self,
        slug: str,
        db_session: AsyncSession
    ) -> None:
        """
        Validate that slug is unique.
        
        Args:
            slug: Slug to validate
            db_session: Database session
            
        Raises:
            ValidationError: If slug is not unique
        """
        query = select(Tenant).where(Tenant.slug == slug)
        result = await db_session.execute(query)
        existing = result.scalar_one_or_none()
        
        if existing:
            raise ValidationError(f"Slug '{slug}' is already taken")


# Global tenant service instance
tenant_service = TenantService()
