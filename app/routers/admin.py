"""
Admin Router - System Admin authentication and basic management endpoints.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.core.database import get_db
from app.core.security import create_access_token, verify_password
from app.models.admin_user import AdminUser
from app.config import settings

router = APIRouter(prefix="/api/admin", tags=["Admin"])


class AdminLoginRequest(BaseModel):
    username_or_email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.post("/auth/login", response_model=TokenResponse, summary="Admin login")
async def admin_login(req: AdminLoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        q = select(AdminUser).where(
            (AdminUser.username == req.username_or_email) | (AdminUser.email == req.username_or_email)
        )
        res = await db.execute(q)
        user: Optional[AdminUser] = res.scalar_one_or_none()
        if not user or not user.is_active or not verify_password(req.password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        # Issue token
        claims = {"role": "admin", "is_super_admin": user.is_super_admin}
        token = create_access_token(subject=user.id, claims=claims, expires_minutes=8 * 60)

        return TokenResponse(access_token=token, expires_in=8 * 60 * 60)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Admin login failed: {e}")
        raise HTTPException(status_code=500, detail="Login failed")



# -------------------- Admin: create tenant + configure tenant admin --------------------
from uuid import uuid4
from app.core.auth_dependencies import require_system_admin
from app.services.tenant_service import tenant_service
from app.core.security import hash_password
from app.services.activity_log_service import log_action
from app.models.tenant import Tenant, TenantPlan


class CreateTenantWithAdminRequest(BaseModel):
    name: str = Field(..., min_length=2)
    contact_email: EmailStr
    contact_name: Optional[str] = None
    slug: Optional[str] = Field(None, min_length=2)
    plan: TenantPlan = TenantPlan.FREE
    trial_days: int = Field(30, ge=0, le=365)

    # Tenant admin credentials
    admin_username: str = Field(..., min_length=3)
    admin_email: EmailStr
    admin_first_name: str = Field(..., min_length=1)
    admin_last_name: str = Field(..., min_length=1)
    admin_password: str = Field(..., min_length=8)


class TenantCreatedResponse(BaseModel):
    id: str
    name: str
    slug: str
    api_key: str


@router.post("/tenants", response_model=TenantCreatedResponse, summary="Create tenant with admin")
async def admin_create_tenant(
    req: CreateTenantWithAdminRequest,
    db: AsyncSession = Depends(get_db),
    admin_payload=Depends(require_system_admin),
    request: Request = None,
) -> TenantCreatedResponse:
    # Create the tenant via service
    tenant: Tenant = await tenant_service.create_tenant(
        name=req.name,
        contact_email=req.contact_email,
        db_session=db,
        slug=req.slug,
        contact_name=req.contact_name,
        plan=req.plan,
        trial_days=req.trial_days,
    )

    # Attach tenant admin cred fields
    tenant.admin_user_id = tenant.admin_user_id or str(uuid4())
    tenant.admin_username = req.admin_username
    tenant.admin_email = req.admin_email
    tenant.admin_first_name = req.admin_first_name
    tenant.admin_last_name = req.admin_last_name
    tenant.admin_password_hash = hash_password(req.admin_password)

    await db.commit()
    await db.refresh(tenant)

    # Activity log
    try:
        ip = request.client.host if request and request.client else None
        ua = request.headers.get("user-agent") if request else None
        await log_action(
            db,
            user_type="admin",
            user_id=admin_payload.get("sub"),
            action="create_tenant",
            resource_type="tenant",
            resource_id=tenant.id,
            details={"name": tenant.name, "slug": tenant.slug},
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        pass

    return TenantCreatedResponse(id=tenant.id, name=tenant.name, slug=tenant.slug, api_key=tenant.api_key)


class UpdateTenantAdminRequest(BaseModel):
    admin_username: Optional[str] = Field(None, min_length=3)
    admin_email: Optional[EmailStr] = None
    admin_first_name: Optional[str] = Field(None, min_length=1)
    admin_last_name: Optional[str] = Field(None, min_length=1)
    admin_password: Optional[str] = Field(None, min_length=8)


@router.put("/tenants/{tenant_id}/admin", summary="Update tenant admin")
async def admin_update_tenant_admin(
    tenant_id: str,
    req: UpdateTenantAdminRequest,
    db: AsyncSession = Depends(get_db),
    admin_payload=Depends(require_system_admin),
    request: Request = None,
):
    tenant = await db.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    if req.admin_username is not None:
        tenant.admin_username = req.admin_username
    if req.admin_email is not None:
        tenant.admin_email = req.admin_email
    if req.admin_first_name is not None:
        tenant.admin_first_name = req.admin_first_name
    if req.admin_last_name is not None:
        tenant.admin_last_name = req.admin_last_name
    if req.admin_password is not None:
        tenant.admin_password_hash = hash_password(req.admin_password)

    await db.commit()

    # Activity log
    try:
        ip = request.client.host if request and request.client else None
        ua = request.headers.get("user-agent") if request else None
        await log_action(
            db,
            user_type="admin",
            user_id=admin_payload.get("sub"),
            action="update_tenant_admin",
            resource_type="tenant",
            resource_id=tenant.id,
            details={"updated_fields": [k for k, v in req.model_dump(exclude_none=True).items()]},
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        pass

    return {"status": "ok"}

# -------------------- Admin: widget configuration --------------------
class UpsertWidgetConfigRequest(BaseModel):
    tenant_id: str = Field(...)
    name: Optional[str] = None
    is_active: Optional[bool] = None
    primary_color: Optional[str] = None
    secondary_color: Optional[str] = None
    chat_icon_color: Optional[str] = None
    background_color: Optional[str] = None
    text_color: Optional[str] = None
    position: Optional[str] = None
    chat_width: Optional[int] = None
    chat_height: Optional[int] = None
    border_radius: Optional[int] = None
    logo_url: Optional[str] = None
    bot_avatar_url: Optional[str] = None
    header_title: Optional[str] = None
    welcome_message: Optional[str] = None
    placeholder_text: Optional[str] = None
    auto_open: Optional[bool] = None
    show_timestamp: Optional[bool] = None
    show_powered_by: Optional[bool] = None
    enable_file_upload: Optional[bool] = None
    enable_feedback: Optional[bool] = None
    display_rules: Optional[dict] = None
    set_active: Optional[bool] = Field(default=False, description="If true, set as active on tenant")


from app.models.widget_configuration import WidgetConfiguration


@router.post("/widgets/upsert", summary="Create or update a widget configuration")
async def upsert_widget_config(
    req: UpsertWidgetConfigRequest,
    db: AsyncSession = Depends(get_db),
    admin_payload=Depends(require_system_admin),
    request: Request = None,
):
    tenant = await db.get(Tenant, req.tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    from uuid import uuid4
    cfg = WidgetConfiguration(
        id=str(uuid4()),
        tenant_id=req.tenant_id,
    )
    for field, value in req.model_dump(exclude_none=True).items():
        if hasattr(cfg, field):
            setattr(cfg, field, value)

    db.add(cfg)
    await db.commit()
    await db.refresh(cfg)

    if req.set_active:
        tenant.active_widget_config_id = cfg.id
        await db.commit()

    # Activity log
    try:
        ip = request.client.host if request and request.client else None
        ua = request.headers.get("user-agent") if request else None
        await log_action(
            db,
            user_type="admin",
            user_id=admin_payload.get("sub"),
            action="upsert_widget_config",
            resource_type="widget_configuration",
            resource_id=cfg.id,
            details={"tenant_id": tenant.id, "set_active": bool(req.set_active)},
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        pass

    return {"id": cfg.id, "status": "ok"}



# -------------------- Admin: list tenants --------------------
from typing import List
from app.models.tenant import TenantStatus
from sqlalchemy import func

class AdminTenantInfo(BaseModel):
    id: str
    name: str
    slug: str
    status: TenantStatus
    plan: str
    contact_email: str
    created_at: str

class AdminTenantListResponse(BaseModel):
    tenants: List[AdminTenantInfo]
    total_count: int


@router.get("/tenants", response_model=AdminTenantListResponse, summary="List tenants")
async def admin_list_tenants(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    admin_payload = Depends(require_system_admin),
) -> AdminTenantListResponse:
    q = select(Tenant).order_by(Tenant.created_at.desc()).offset(skip).limit(limit)
    res = await db.execute(q)
    items = res.scalars().all()

    cq = select(func.count(Tenant.id))
    total = (await db.execute(cq)).scalar() or 0

    return AdminTenantListResponse(
        tenants=[AdminTenantInfo(
            id=t.id,
            name=t.name,
            slug=t.slug,
            status=t.status,
            plan=t.plan.value if hasattr(t.plan, 'value') else str(t.plan),
            contact_email=t.contact_email,
            created_at=t.created_at.isoformat(),
        ) for t in items],
        total_count=total,
    )


# -------------------- Admin: widget list and set active --------------------
class AdminWidgetListResponse(BaseModel):
    widgets: list[dict]


@router.get("/widgets/{tenant_id}", response_model=AdminWidgetListResponse, summary="List widget configurations for a tenant")
async def admin_list_widgets(
    tenant_id: str,
    db: AsyncSession = Depends(get_db),
    admin_payload=Depends(require_system_admin),
) -> AdminWidgetListResponse:
    tenant = await db.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    rows = (await db.execute(select(WidgetConfiguration).where(WidgetConfiguration.tenant_id == tenant_id))).scalars().all()
    return AdminWidgetListResponse(widgets=[{
        "id": w.id,
        "name": w.name,
        "is_active": w.is_active,
        "position": w.position,
        "primary_color": w.primary_color,
        "welcome_message": w.welcome_message,
        "created_at": w.created_at.isoformat(),
    } for w in rows])


class SetActiveWidgetRequest(BaseModel):
    widget_id: str


@router.put("/widgets/{tenant_id}/active", summary="Set active widget for tenant")
async def admin_set_active_widget(
    tenant_id: str,
    req: SetActiveWidgetRequest,
    db: AsyncSession = Depends(get_db),
    admin_payload=Depends(require_system_admin),
    request: Request = None,
):
    tenant = await db.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    cfg = await db.get(WidgetConfiguration, req.widget_id)
    if not cfg or cfg.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Widget config not found")

    tenant.active_widget_config_id = cfg.id
    await db.commit()

    # Activity log
    try:
        ip = request.client.host if request and request.client else None
        ua = request.headers.get("user-agent") if request else None
        await log_action(
            db,
            user_type="admin",
            user_id=admin_payload.get("sub"),
            action="set_active_widget",
            resource_type="widget_configuration",
            resource_id=cfg.id,
            details={"tenant_id": tenant.id},
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        pass

    return {"status": "ok"}
