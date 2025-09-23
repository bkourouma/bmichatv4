"""
BMI Chat Application - UserActivityLog Model

Audit log for admin and tenant admin actions.
"""

from sqlalchemy import Column, String, JSON, ForeignKey

from app.models.base import BaseModel


class UserActivityLog(BaseModel):
    __tablename__ = "user_activity_logs"

    user_type = Column(String(10), nullable=False)  # 'admin' or 'tenant'
    user_id = Column(String, nullable=False)
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=True, index=True)

    action = Column(String(50), nullable=False)
    resource_type = Column(String(50), nullable=True)
    resource_id = Column(String, nullable=True)
    details = Column(JSON, nullable=True)

    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String, nullable=True)

    def __repr__(self) -> str:
        return f"<UserActivityLog(id={self.id}, user_type={self.user_type}, action={self.action})>"

