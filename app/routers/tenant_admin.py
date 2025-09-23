"""
Tenant Admin Router - Auth endpoints for tenant-level admin accounts stored on Tenant.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.core.database import get_db
from app.core.security import create_access_token, verify_password
from app.models.tenant import Tenant

router = APIRouter(prefix="/api/tenant/auth", tags=["Tenant Admin Auth"])


class TenantAdminLoginRequest(BaseModel):
    tenant_slug_or_id: str = Field(..., min_length=2)
    username_or_email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.post("/login", response_model=TokenResponse, summary="Tenant admin login")
async def tenant_admin_login(req: TenantAdminLoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        # Resolve tenant by slug or id
        q = select(Tenant).where((Tenant.slug == req.tenant_slug_or_id) | (Tenant.id == req.tenant_slug_or_id))
        res = await db.execute(q)
        tenant: Optional[Tenant] = res.scalar_one_or_none()
        if not tenant or not tenant.is_active:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

        # Validate credentials
        if not tenant.admin_username and not tenant.admin_email:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin not configured for tenant")

        user_ok = req.username_or_email in [tenant.admin_username, tenant.admin_email]
        if not user_ok or not tenant.admin_password_hash or not verify_password(req.password, tenant.admin_password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        # Issue token containing tenant context
        claims = {"role": "tenant_admin", "tenant_id": tenant.id, "tenant_slug": tenant.slug}
        token = create_access_token(subject=tenant.admin_user_id or tenant.id, claims=claims, expires_minutes=24 * 60)

        return TokenResponse(access_token=token, expires_in=24 * 60 * 60)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Tenant admin login failed: {e}")
        raise HTTPException(status_code=500, detail="Login failed")

