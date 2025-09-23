"""
BMI Chat Application - Tenant Middleware

This module provides middleware for tenant identification and context management.
Handles tenant authentication and request context for multi-tenant support.
"""

from typing import Optional, Callable, Any
from fastapi import Request, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.core.database import get_db
from app.models.tenant import Tenant
from app.services.tenant_service import tenant_service
from app.core.exceptions import AuthenticationError


# Security scheme for API key authentication
security = HTTPBearer(auto_error=False)


class TenantContext:
    """
    Tenant context for request-scoped tenant information.
    """
    
    def __init__(self):
        self.tenant: Optional[Tenant] = None
        self.is_authenticated: bool = False
    
    def set_tenant(self, tenant: Tenant) -> None:
        """Set the current tenant."""
        self.tenant = tenant
        self.is_authenticated = True
    
    def get_tenant_id(self) -> Optional[str]:
        """Get current tenant ID."""
        return self.tenant.id if self.tenant else None
    
    def require_tenant(self) -> Tenant:
        """Get tenant or raise exception if not authenticated."""
        if not self.tenant:
            raise AuthenticationError("Tenant authentication required")
        return self.tenant


# Global tenant context (will be replaced with request-scoped context)
tenant_context = TenantContext()


async def get_tenant_from_request(
    request: Request,
    db: AsyncSession = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[Tenant]:
    """
    Extract tenant from request using various methods.

    Priority order:
    1. Authorization header (Bearer token) - supports both API keys and JWT tokens
    2. X-Tenant-API-Key header
    3. Query parameter 'api_key'

    Args:
        request: FastAPI request
        db: Database session
        credentials: HTTP authorization credentials

    Returns:
        Tenant if found, None otherwise
    """
    token_or_key = None

    try:
        # Method 1: Authorization header (Bearer token)
        if credentials and credentials.credentials:
            token_or_key = credentials.credentials
            logger.debug(f"🔑 Using token/key from Authorization header")

        # Method 2: X-Tenant-API-Key header
        elif "x-tenant-api-key" in request.headers:
            token_or_key = request.headers["x-tenant-api-key"]
            logger.debug(f"🔑 Using API key from X-Tenant-API-Key header")

        # Method 3: Query parameter
        elif "api_key" in request.query_params:
            token_or_key = request.query_params["api_key"]
            logger.debug(f"🔑 Using API key from query parameter")

        # Method 4: No fallback – require explicit tenant credentials
        else:
            logger.debug("🔑 No token/key found in request; no tenant will be set")
            return None

        if token_or_key:
            # First, try to decode as JWT token (for tenant admin authentication)
            tenant = await _get_tenant_from_jwt(token_or_key, db)
            if tenant:
                logger.info(f"✅ Authenticated tenant via JWT: {tenant.name} (ID: {tenant.id})")
                return tenant

            # If JWT fails, try as API key (for direct API access)
            tenant = await tenant_service.get_tenant_by_api_key(token_or_key, db)

            if tenant:
                # Validate tenant access
                if await tenant_service.validate_tenant_access(tenant):
                    logger.info(f"✅ Authenticated tenant via API key: {tenant.name} (ID: {tenant.id})")
                    return tenant
                else:
                    logger.warning(f"❌ Tenant access denied: {tenant.name}")
                    return None
            else:
                logger.warning(f"❌ Invalid token/key: {token_or_key[:10]}...")
                return None

        return None

    except Exception as e:
        logger.error(f"❌ Error extracting tenant from request: {str(e)}")
        return None


async def _get_tenant_from_jwt(token: str, db: AsyncSession) -> Optional[Tenant]:
    """
    Extract tenant from JWT token.

    Args:
        token: JWT token string
        db: Database session

    Returns:
        Tenant if found and valid, None otherwise
    """
    try:
        from jose import jwt, JWTError
        from app.config import settings
        from sqlalchemy import select

        # Decode JWT token
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])

        # Check if it's a tenant admin token
        if payload.get("role") == "tenant_admin" and payload.get("tenant_id"):
            tenant_id = payload.get("tenant_id")
            logger.info(f"🔍 JWT contains tenant_id: {tenant_id}")

            # Get tenant from database
            query = select(Tenant).where(Tenant.id == tenant_id)
            result = await db.execute(query)
            tenant = result.scalar_one_or_none()

            if tenant and tenant.is_active:
                logger.info(f"🔍 Found tenant in database: {tenant.name} (ID: {tenant.id})")
                # Validate tenant access
                if await tenant_service.validate_tenant_access(tenant):
                    logger.info(f"✅ Tenant access validated for JWT: {tenant.name}")
                    return tenant
                else:
                    logger.warning(f"❌ Tenant access denied for JWT: {tenant.name}")
                    return None
            else:
                logger.warning(f"❌ Tenant not found or inactive for JWT: {tenant_id}")
                return None

        # Not a tenant admin token
        return None

    except JWTError:
        # Not a valid JWT token, will try as API key
        return None
    except Exception as e:
        logger.error(f"❌ Error decoding JWT token: {str(e)}")
        return None


async def get_default_tenant(db: AsyncSession) -> Optional[Tenant]:
    """
    Get default tenant for backward compatibility.
    
    Args:
        db: Database session
        
    Returns:
        Default tenant if exists
    """
    try:
        # Try to get tenant with slug 'default'
        return await tenant_service.get_tenant_by_slug("default", db)
    except Exception as e:
        logger.error(f"❌ Error getting default tenant: {str(e)}")
        return None


async def require_tenant(
    request: Request,
    db: AsyncSession = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Tenant:
    """
    Dependency that requires tenant authentication.
    
    Args:
        request: FastAPI request
        db: Database session
        credentials: HTTP authorization credentials
        
    Returns:
        Authenticated tenant
        
    Raises:
        HTTPException: If tenant authentication fails
    """
    tenant = await get_tenant_from_request(request, db, credentials)
    
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing tenant API key",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return tenant


async def optional_tenant(
    request: Request,
    db: AsyncSession = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[Tenant]:
    """
    Dependency that optionally extracts tenant (for backward compatibility).
    
    Args:
        request: FastAPI request
        db: Database session
        credentials: HTTP authorization credentials
        
    Returns:
        Tenant if authenticated, None otherwise
    """
    return await get_tenant_from_request(request, db, credentials)


def tenant_middleware():
    """
    Middleware factory for tenant context management.
    
    Returns:
        Middleware function
    """
    async def middleware(request: Request, call_next: Callable) -> Any:
        """
        Tenant middleware that sets tenant context for each request.
        
        Args:
            request: FastAPI request
            call_next: Next middleware/handler
            
        Returns:
            Response
        """
        # Reset tenant context
        tenant_context.tenant = None
        tenant_context.is_authenticated = False
        
        try:
            # Try to extract tenant from request
            # Note: We can't use Depends here, so we'll extract manually
            db_gen = get_db()
            db = await db_gen.__anext__()
            
            try:
                tenant = await get_tenant_from_request(request, db, None)
                if tenant:
                    tenant_context.set_tenant(tenant)
                    logger.debug(f"🏢 Request tenant: {tenant.name}")
                else:
                    logger.debug("🏢 No tenant for request")
            finally:
                await db_gen.aclose()
            
        except Exception as e:
            logger.error(f"❌ Tenant middleware error: {str(e)}")
        
        # Process request
        response = await call_next(request)
        
        return response
    
    return middleware
