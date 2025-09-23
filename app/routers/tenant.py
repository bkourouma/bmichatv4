"""
BMI Chat Application - Tenant Router

This module provides tenant management endpoints for multi-tenant support.
Handles tenant creation, authentication, and management operations.
"""

from typing import List, Optional, Dict, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field, EmailStr
from loguru import logger

from app.config import settings
from app.core.database import get_db
from app.core.exceptions import ValidationError, AuthenticationError
from app.core.tenant_middleware import require_tenant, optional_tenant
from app.models.tenant import Tenant, TenantStatus, TenantPlan
from app.services.tenant_service import tenant_service


router = APIRouter()


# Request/Response Models
class TenantCreateRequest(BaseModel):
    """Request model for creating a new tenant."""
    name: str = Field(..., min_length=2, max_length=255, description="Organization name")
    contact_email: EmailStr = Field(..., description="Contact email address")
    contact_name: Optional[str] = Field(None, max_length=255, description="Contact person name")
    slug: Optional[str] = Field(None, min_length=2, max_length=50, description="URL-friendly identifier")
    plan: TenantPlan = Field(default=TenantPlan.FREE, description="Subscription plan")
    trial_days: int = Field(default=30, ge=0, le=365, description="Trial period in days")


class TenantResponse(BaseModel):
    """Response model for tenant information."""
    id: str
    name: str
    slug: str
    contact_email: str
    contact_name: Optional[str]
    status: str
    plan: str
    is_trial: bool
    trial_ends_at: Optional[str]
    api_key: str
    max_documents: int
    max_users: int
    max_storage_mb: int
    document_count: int
    user_count: int
    storage_used_mb: int
    total_messages: int
    created_at: str


class TenantUpdateRequest(BaseModel):
    """Request model for updating tenant information."""
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    contact_email: Optional[EmailStr] = None
    contact_name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)
    website: Optional[str] = Field(None, max_length=255)


class TenantStatsResponse(BaseModel):
    """Response model for tenant statistics."""
    tenant_id: str
    tenant_name: str
    document_count: int
    user_count: int
    storage_used_mb: int
    total_messages: int
    limits: Dict[str, bool]
    usage_percentage: Dict[str, float]


# Endpoints
@router.post("/tenants", response_model=TenantResponse, summary="Create new tenant")
async def create_tenant(
    request: TenantCreateRequest,
    db: AsyncSession = Depends(get_db)
) -> TenantResponse:
    """
    Create a new tenant organization.
    
    Args:
        request: Tenant creation request
        db: Database session
        
    Returns:
        Created tenant information
        
    Raises:
        HTTPException: If creation fails
    """
    try:
        logger.info(f"🏢 Creating tenant: {request.name}")
        
        tenant = await tenant_service.create_tenant(
            name=request.name,
            contact_email=request.contact_email,
            db_session=db,
            slug=request.slug,
            contact_name=request.contact_name,
            plan=request.plan,
            trial_days=request.trial_days
        )
        
        return TenantResponse(**tenant.to_dict())
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ Failed to create tenant: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create tenant"
        )


@router.get("/tenants/me", response_model=TenantResponse, summary="Get current tenant info")
async def get_current_tenant(
    tenant: Tenant = Depends(require_tenant)
) -> TenantResponse:
    """
    Get current authenticated tenant information.
    
    Args:
        tenant: Current authenticated tenant
        
    Returns:
        Tenant information
    """
    return TenantResponse(**tenant.to_dict())


@router.put("/tenants/me", response_model=TenantResponse, summary="Update current tenant")
async def update_current_tenant(
    request: TenantUpdateRequest,
    tenant: Tenant = Depends(require_tenant),
    db: AsyncSession = Depends(get_db)
) -> TenantResponse:
    """
    Update current authenticated tenant information.
    
    Args:
        request: Update request
        tenant: Current authenticated tenant
        db: Database session
        
    Returns:
        Updated tenant information
    """
    try:
        logger.info(f"🏢 Updating tenant: {tenant.name}")
        
        # Update fields
        if request.name is not None:
            tenant.name = request.name
        if request.contact_email is not None:
            tenant.contact_email = request.contact_email
        if request.contact_name is not None:
            tenant.contact_name = request.contact_name
        if request.description is not None:
            tenant.description = request.description
        if request.phone is not None:
            tenant.phone = request.phone
        if request.website is not None:
            tenant.website = request.website
        
        await db.commit()
        await db.refresh(tenant)
        
        logger.info(f"✅ Updated tenant: {tenant.name}")
        return TenantResponse(**tenant.to_dict())
        
    except Exception as e:
        logger.error(f"❌ Failed to update tenant: {str(e)}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update tenant"
        )


@router.get("/tenants/me/stats", response_model=TenantStatsResponse, summary="Get tenant statistics")
async def get_tenant_stats(
    tenant: Tenant = Depends(require_tenant)
) -> TenantStatsResponse:
    """
    Get current tenant usage statistics and limits.
    
    Args:
        tenant: Current authenticated tenant
        
    Returns:
        Tenant statistics
    """
    limits = tenant.is_within_limits()
    
    # Calculate usage percentages
    usage_percentage = {
        "documents": (tenant.document_count / tenant.max_documents * 100) if tenant.max_documents > 0 else 0,
        "users": (tenant.user_count / tenant.max_users * 100) if tenant.max_users > 0 else 0,
        "storage": (tenant.storage_used_mb / tenant.max_storage_mb * 100) if tenant.max_storage_mb > 0 else 0,
    }
    
    return TenantStatsResponse(
        tenant_id=tenant.id,
        tenant_name=tenant.name,
        document_count=tenant.document_count,
        user_count=tenant.user_count,
        storage_used_mb=tenant.storage_used_mb,
        total_messages=tenant.total_messages,
        limits=limits,
        usage_percentage=usage_percentage
    )


@router.post("/tenants/me/regenerate-api-key", response_model=Dict[str, str], summary="Regenerate API key")
async def regenerate_api_key(
    tenant: Tenant = Depends(require_tenant),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Regenerate API key for current tenant.
    
    Args:
        tenant: Current authenticated tenant
        db: Database session
        
    Returns:
        New API key
    """
    try:
        logger.info(f"🔑 Regenerating API key for tenant: {tenant.name}")
        
        # Generate new API key
        new_api_key = tenant_service._generate_api_key()
        tenant.api_key = new_api_key
        
        await db.commit()
        
        logger.info(f"✅ Regenerated API key for tenant: {tenant.name}")
        return {"api_key": new_api_key}
        
    except Exception as e:
        logger.error(f"❌ Failed to regenerate API key: {str(e)}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to regenerate API key"
        )
