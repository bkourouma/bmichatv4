"""
Activity Log Service - write audit log entries
"""

from typing import Optional, Dict, Any
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_activity_log import UserActivityLog


async def log_action(
    db: AsyncSession,
    *,
    user_type: str,
    user_id: str,
    action: str,
    tenant_id: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> None:
    entry = UserActivityLog(
        id=str(uuid4()),
        user_type=user_type,
        user_id=user_id,
        tenant_id=tenant_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(entry)
    await db.commit()

