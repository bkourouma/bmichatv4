"""
Tenant Admin Portal Router - profile and document management (tenant scoped via JWT).
"""

from typing import Optional
from uuid import uuid4
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Request
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field, EmailStr

from app.core.database import get_db
from app.services.activity_log_service import log_action
from app.config import settings
from app.core.auth_dependencies import require_tenant_admin
from app.models.tenant import Tenant
from app.services.document_manager import DocumentManager
from app.models import Document, DocumentStatus

router = APIRouter(prefix="/api/tenant", tags=["Tenant Portal"])

doc_manager = DocumentManager()


class ProfileResponse(BaseModel):
    id: str
    name: str
    slug: str
    contact_email: str
    contact_name: Optional[str] = None
    description: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2)
    contact_email: Optional[EmailStr] = None
    contact_name: Optional[str] = None
    description: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None


@router.get("/profile", response_model=ProfileResponse, summary="Get tenant profile")
async def get_profile(
    payload = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    tenant = await db.get(Tenant, payload["tenant_id"])
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return ProfileResponse(
        id=tenant.id,
        name=tenant.name,
        slug=tenant.slug,
        contact_email=tenant.contact_email,
        contact_name=tenant.contact_name,
        description=tenant.description,
        phone=tenant.phone,
        website=tenant.website,
    )


@router.put("/profile", response_model=ProfileResponse, summary="Update tenant profile")
async def update_profile(
    req: ProfileUpdateRequest,
    payload = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
    request: Request = None,
) -> ProfileResponse:
    tenant = await db.get(Tenant, payload["tenant_id"])
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # Apply updates
    if req.name is not None:
        tenant.name = req.name
    if req.contact_email is not None:
        tenant.contact_email = req.contact_email
    if req.contact_name is not None:
        tenant.contact_name = req.contact_name
    if req.description is not None:
        tenant.description = req.description
    if req.phone is not None:
        tenant.phone = req.phone
    if req.website is not None:
        tenant.website = req.website

    await db.commit()
    await db.refresh(tenant)

    # Activity log
    try:
        ip = request.client.host if request and request.client else None
        ua = request.headers.get("user-agent") if request else None
        await log_action(
            db,
            user_type="tenant",
            user_id=payload.get("sub"),
            action="update_profile",
            tenant_id=tenant.id,
            resource_type="tenant",
            resource_id=tenant.id,
            details=req.model_dump(exclude_none=True),
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        pass

    return ProfileResponse(
        id=tenant.id,
        name=tenant.name,
        slug=tenant.slug,
        contact_email=tenant.contact_email,
        contact_name=tenant.contact_name,
        description=tenant.description,
        phone=tenant.phone,
        website=tenant.website,
    )


class TenantDocInfo(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size: int
    status: str
    created_at: str
    chunk_count: Optional[int] = None


class TenantDocListResponse(BaseModel):
    documents: list[TenantDocInfo]
    total_count: int


@router.post("/documents/upload", response_model=TenantDocInfo, summary="Tenant upload document")
async def tenant_upload_document(
    file: UploadFile = File(...),
    keywords: Optional[str] = None,
    payload = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
    request: Request = None,
) -> TenantDocInfo:
    if not file:
        raise HTTPException(status_code=400, detail="No file uploaded")

    # Tenant limits
    from sqlalchemy import select, func
    tenant = await db.get(Tenant, payload["tenant_id"])
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # Validate single file size based on settings
    max_size_str = settings.max_upload_size
    if max_size_str.endswith('MB'):
        max_size_bytes = int(max_size_str[:-2]) * 1024 * 1024
    elif max_size_str.endswith('KB'):
        max_size_bytes = int(max_size_str[:-2]) * 1024
    else:
        max_size_bytes = int(max_size_str)

    content = await file.read()
    if len(content) > max_size_bytes:
        raise HTTPException(status_code=413, detail=f"File too large. Max allowed: {settings.max_upload_size}")

    # Enforce tenant document count limit
    doc_count = (await db.execute(
        select(func.count()).select_from(Document).where(
            Document.tenant_id == tenant.id,
            Document.status != DocumentStatus.DELETED,
        )
    )).scalar() or 0
    if doc_count >= tenant.max_documents:
        raise HTTPException(status_code=403, detail="Document limit reached for this tenant")

    # Enforce tenant storage limit (approximate by current + new file bytes)
    total_bytes = (await db.execute(
        select(func.sum(Document.file_size)).where(
            Document.tenant_id == tenant.id,
            Document.status != DocumentStatus.DELETED,
        )
    )).scalar() or 0
    if total_bytes + len(content) > tenant.max_storage_mb * 1024 * 1024:
        raise HTTPException(status_code=403, detail="Storage limit exceeded for this tenant")

    document = await doc_manager.upload_document(
        file_content=content,
        filename=file.filename,
        db_session=db,
        keywords=keywords,
        tenant_id=payload["tenant_id"],
    )
    # Activity log
    try:
        ip = request.client.host if request and request.client else None
        ua = request.headers.get("user-agent") if request else None
        await log_action(
            db,
            user_type="tenant",
            user_id=payload.get("sub"),
            action="upload_document",
            tenant_id=payload["tenant_id"],
            resource_type="document",
            resource_id=document.id,
            details={"filename": document.original_filename, "size": document.file_size},
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        pass

    return TenantDocInfo(
        id=document.id,
        filename=document.original_filename,
        file_type=document.file_type.value,
        file_size=document.file_size,
        status=document.status.value,
        created_at=document.created_at.isoformat(),
        chunk_count=document.chunk_count,
    )


@router.get("/documents", response_model=TenantDocListResponse, summary="Tenant list documents")
async def tenant_list_documents(
    skip: int = 0,
    limit: int = 100,
    payload = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
) -> TenantDocListResponse:
    # Reuse manager, but we need tenant scoping; current list_documents is global.
    # For now do a manual scoped query via service layer in manager.
    from sqlalchemy import select, func
    from app.models.document import Document, DocumentStatus

    q = select(Document).where(Document.status != DocumentStatus.DELETED, Document.tenant_id == payload["tenant_id"]).order_by(Document.created_at.desc()).offset(skip).limit(limit)
    res = await db.execute(q)
    docs = res.scalars().all()

    cq = select(func.count(Document.id)).where(Document.status != DocumentStatus.DELETED, Document.tenant_id == payload["tenant_id"])
    cnt = (await db.execute(cq)).scalar() or 0

    return TenantDocListResponse(
        documents=[TenantDocInfo(
            id=d.id,
            filename=d.original_filename,
            file_type=d.file_type.value,
            file_size=d.file_size,
            status=d.status.value,
            created_at=d.created_at.isoformat(),
            chunk_count=d.chunk_count,
        ) for d in docs],
        total_count=cnt,
    )


@router.delete("/documents/{document_id}", summary="Tenant delete document")
async def tenant_delete_document(
    document_id: str,
    payload = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
    request: Request = None,
):
    # Ensure document belongs to tenant
    from sqlalchemy import select
    from app.models.document import Document

    res = await db.execute(select(Document).where(Document.id == document_id, Document.tenant_id == payload["tenant_id"]))
    doc = res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Use manager to delete
    ok = await doc_manager.delete_document(document_id=document_id, db_session=db)
    if not ok:
        raise HTTPException(status_code=500, detail="Failed to delete document")

    # Activity log
    try:
        ip = request.client.host if request and request.client else None
        ua = request.headers.get("user-agent") if request else None
        await log_action(
            db,
            user_type="tenant",
            user_id=payload.get("sub"),
            action="delete_document",
            tenant_id=payload["tenant_id"],
            resource_type="document",
            resource_id=document_id,
            details=None,
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        pass

    return {"status": "ok"}



# -------------------- Tenant widget get/update --------------------
from app.models.widget_configuration import WidgetConfiguration
from sqlalchemy import select

class TenantWidgetGetResponse(BaseModel):
    id: Optional[str] = None
    position: str
    primary_color: str
    welcome_message: Optional[str] = None
    is_active: bool


@router.get("/widget", response_model=TenantWidgetGetResponse, summary="Get tenant active widget config")
async def tenant_get_widget(
    payload = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
) -> TenantWidgetGetResponse:
    tenant = await db.get(Tenant, payload["tenant_id"])
    if tenant and tenant.active_widget_config_id:
        cfg = await db.get(WidgetConfiguration, tenant.active_widget_config_id)
        if cfg:
            return TenantWidgetGetResponse(
                id=cfg.id,
                position=cfg.position,
                primary_color=cfg.primary_color,
                welcome_message=cfg.welcome_message,
                is_active=cfg.is_active,
            )
    # fallback minimal default
    return TenantWidgetGetResponse(
        id=None,
        position="bottom-right",
        primary_color="#007bff",
        welcome_message=None,
        is_active=True,
    )


class TenantWidgetUpdateRequest(BaseModel):
    position: Optional[str] = None
    primary_color: Optional[str] = None
    welcome_message: Optional[str] = None
    is_active: Optional[bool] = None


@router.put("/widget", summary="Update tenant widget config (upserts and sets active)")
async def tenant_update_widget(
    req: TenantWidgetUpdateRequest,
    payload = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
    request: Request = None,
):
    tenant = await db.get(Tenant, payload["tenant_id"])
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    cfg = None
    if tenant.active_widget_config_id:
        cfg = await db.get(WidgetConfiguration, tenant.active_widget_config_id)

    if not cfg:
        from uuid import uuid4
        cfg = WidgetConfiguration(id=str(uuid4()), tenant_id=tenant.id)
        db.add(cfg)
        await db.flush()
        tenant.active_widget_config_id = cfg.id

    if req.position is not None:
        cfg.position = req.position
    if req.primary_color is not None:
        cfg.primary_color = req.primary_color
    if req.welcome_message is not None:
        cfg.welcome_message = req.welcome_message
    if req.is_active is not None:
        cfg.is_active = req.is_active

    await db.commit()

    # Activity log
    try:
        ip = request.client.host if request and request.client else None
        ua = request.headers.get("user-agent") if request else None
        await log_action(
            db,
            user_type="tenant",
            user_id=payload.get("sub"),
            action="update_widget",
            tenant_id=tenant.id,
            resource_type="widget_configuration",
            resource_id=cfg.id,
            details=req.model_dump(exclude_none=True),
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        pass

    return {"status": "ok", "id": cfg.id}
