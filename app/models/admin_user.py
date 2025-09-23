"""
BMI Chat Application - AdminUser Model

System administrator accounts for platform-wide management.
"""

from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime

from app.models.base import BaseModel


class AdminUser(BaseModel):
    """System admin user model."""

    __tablename__ = "admin_users"

    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    password_hash = Column(String(255), nullable=False)

    is_super_admin = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    last_login = Column(DateTime, nullable=True)

    def __repr__(self) -> str:
        return f"<AdminUser(id={self.id}, username={self.username}, email={self.email})>"

