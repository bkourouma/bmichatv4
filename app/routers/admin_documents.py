"""
Admin Documents Router - cross-tenant document listings.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel

from app.core.database import get_db
from app.core.auth_dependencies import require_system_admin
from app.models.document import Document, DocumentStatus, DocumentType
from app.models.tenant import Tenant
from app.config import settings
from app.services.document_manager import DocumentManager

router = APIRouter(prefix="/api/admin/documents", tags=["Admin Documents"])

doc_manager = DocumentManager()



class AdminDocInfo(BaseModel):
    id: str
    tenant_id: str
    filename: str
    status: str
    file_type: str
    file_size: int
    created_at: str


class AdminDocListResponse(BaseModel):
    documents: list[AdminDocInfo]
    total_count: int


@router.get("", response_model=AdminDocListResponse, summary="List documents across tenants with filters")
async def admin_list_documents(
    tenant_id: Optional[str] = None,
    status: Optional[DocumentStatus] = None,
    file_type: Optional[DocumentType] = None,
    q: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    admin_payload=Depends(require_system_admin),
) -> AdminDocListResponse:
    query = select(Document).where(Document.status != DocumentStatus.DELETED)
    count_q = select(func.count(Document.id)).where(Document.status != DocumentStatus.DELETED)

    if tenant_id:
        query = query.where(Document.tenant_id == tenant_id)
        count_q = count_q.where(Document.tenant_id == tenant_id)
    if status:
        query = query.where(Document.status == status)
        count_q = count_q.where(Document.status == status)
    if file_type:
        query = query.where(Document.file_type == file_type)
        count_q = count_q.where(Document.file_type == file_type)
    if q:
        from sqlalchemy import or_
        like = f"%{q}%"
        cond = or_(Document.original_filename.ilike(like), Document.title.ilike(like), Document.author.ilike(like))
        query = query.where(cond)
        count_q = count_q.where(cond)

    query = query.order_by(Document.created_at.desc()).offset(skip).limit(limit)

    docs = (await db.execute(query)).scalars().all()
    total = (await db.execute(count_q)).scalar() or 0

    return AdminDocListResponse(
        documents=[AdminDocInfo(
            id=d.id,
            tenant_id=d.tenant_id,
            filename=d.original_filename,
            status=d.status.value,
            file_type=d.file_type.value,
            file_size=d.file_size,
            created_at=d.created_at.isoformat(),
        ) for d in docs],
        total_count=total,
    )


# -------------------- Admin: upload document for a specific tenant --------------------
@router.post("/upload", summary="Admin upload document for a tenant")
async def admin_upload_document(
    tenant_id: str = Form(...),
    file: UploadFile = File(...),
    keywords: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    admin_payload=Depends(require_system_admin),
):
    # Validate tenant exists
    tenant = await db.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # Validate single file size based on settings
    max_size_str = settings.max_upload_size
    if max_size_str.endswith("MB"):
        max_size_bytes = int(max_size_str[:-2]) * 1024 * 1024
    elif max_size_str.endswith("KB"):
        max_size_bytes = int(max_size_str[:-2]) * 1024
    else:
        max_size_bytes = int(max_size_str)

    content = await file.read()
    if len(content) > max_size_bytes:
        raise HTTPException(status_code=413, detail=f"File too large. Max allowed: {settings.max_upload_size}")

    # Enforce tenant limits similar to tenant portal
    from sqlalchemy import select
    doc_count = (
        await db.execute(
            select(func.count()).select_from(Document).where(
                Document.tenant_id == tenant.id,
                Document.status != DocumentStatus.DELETED,
            )
        )
    ).scalar() or 0
    if doc_count >= tenant.max_documents:
        raise HTTPException(status_code=403, detail="Document limit reached for this tenant")

    total_bytes = (
        await db.execute(
            select(func.sum(Document.file_size)).where(
                Document.tenant_id == tenant.id,
                Document.status != DocumentStatus.DELETED,
            )
        )
    ).scalar() or 0
    if total_bytes + len(content) > tenant.max_storage_mb * 1024 * 1024:
        raise HTTPException(status_code=403, detail="Storage limit exceeded for this tenant")

    # Upload using manager
    document = await doc_manager.upload_document(
        file_content=content,
        filename=file.filename,
        db_session=db,
        keywords=keywords,
        tenant_id=tenant.id,
    )

    return {
        "id": document.id,
        "tenant_id": document.tenant_id,
        "filename": document.original_filename,
        "status": document.status.value,
        "file_type": document.file_type.value,
        "file_size": document.file_size,
        "created_at": document.created_at.isoformat(),
    }

