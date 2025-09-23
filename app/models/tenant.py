"""
BMI Chat Application - Tenant Model

This module defines the Tenant model for multi-tenant support.
Each tenant represents an organization/client using the BMI Chat system.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, JSON, ForeignKey
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class TenantStatus(str, Enum):
    """Tenant status enumeration."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    TRIAL = "trial"


class TenantPlan(str, Enum):
    """Tenant subscription plan enumeration."""
    FREE = "free"
    BASIC = "basic"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class Tenant(BaseModel):
    """
    Tenant model for multi-tenant support.
    
    Each tenant represents an organization/client with their own
    isolated data, configuration, and settings.
    """
    
    __tablename__ = "tenants"
    
    # Organization information
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)  # URL-friendly identifier
    description = Column(Text, nullable=True)
    
    # Contact information
    contact_email = Column(String(255), nullable=False)
    contact_name = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    website = Column(String(255), nullable=True)
    
    # Subscription and status
    status = Column(String(20), default=TenantStatus.TRIAL, nullable=False)
    plan = Column(String(20), default=TenantPlan.FREE, nullable=False)
    trial_ends_at = Column(DateTime, nullable=True)
    subscription_ends_at = Column(DateTime, nullable=True)
    
    # API access
    api_key = Column(String(255), unique=True, nullable=False, index=True)
    api_key_last_used = Column(DateTime, nullable=True)
    
    # Configuration and limits
    settings = Column(JSON, nullable=True)  # Tenant-specific settings
    max_documents = Column(Integer, default=100, nullable=False)
    max_users = Column(Integer, default=1000, nullable=False)
    max_storage_mb = Column(Integer, default=1000, nullable=False)  # 1GB default
    
    # Usage statistics
    document_count = Column(Integer, default=0, nullable=False)
    user_count = Column(Integer, default=0, nullable=False)
    storage_used_mb = Column(Integer, default=0, nullable=False)
    total_messages = Column(Integer, default=0, nullable=False)
    
    # Flags
    is_active = Column(Boolean, default=True, nullable=False)
    is_trial = Column(Boolean, default=True, nullable=False)
    
    # Tenant admin (single admin per tenant)
    admin_user_id = Column(String, nullable=True)
    admin_username = Column(String(100), nullable=True)
    admin_email = Column(String(255), nullable=True)
    admin_first_name = Column(String(100), nullable=True)
    admin_last_name = Column(String(100), nullable=True)
    admin_password_hash = Column(String(255), nullable=True)
    admin_last_login = Column(DateTime, nullable=True)

    # Widget config reference
    active_widget_config_id = Column(String, ForeignKey("widget_configurations.id"), nullable=True)

    # Relationships
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="tenant", cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="tenant", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Tenant(id={self.id}, name={self.name}, slug={self.slug})>"

    def is_within_limits(self) -> Dict[str, bool]:
        """
        Check if tenant is within usage limits.
        
        Returns:
            Dict with limit check results
        """
        return {
            "documents": self.document_count < self.max_documents,
            "users": self.user_count < self.max_users,
            "storage": self.storage_used_mb < self.max_storage_mb,
            "active": self.is_active and self.status == TenantStatus.ACTIVE
        }
    
    def get_settings(self, key: str, default: Any = None) -> Any:
        """
        Get a specific setting value.
        
        Args:
            key: Setting key
            default: Default value if key not found
            
        Returns:
            Setting value or default
        """
        if not self.settings:
            return default
        return self.settings.get(key, default)
    
    def update_settings(self, key: str, value: Any) -> None:
        """
        Update a specific setting.
        
        Args:
            key: Setting key
            value: Setting value
        """
        if not self.settings:
            self.settings = {}
        self.settings[key] = value
    
    def increment_usage(self, documents: int = 0, users: int = 0, storage_mb: int = 0, messages: int = 0) -> None:
        """
        Increment usage counters.

        Args:
            documents: Number of documents to add
            users: Number of users to add
            storage_mb: Storage in MB to add
            messages: Number of messages to add
        """
        self.document_count += documents
        self.user_count += users
        self.storage_used_mb += storage_mb
        self.total_messages += messages

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with safe fields only."""
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "contact_email": self.contact_email,
            "contact_name": self.contact_name,
            "phone": self.phone,
            "website": self.website,
            "status": self.status,
            "plan": self.plan,
            "trial_ends_at": self.trial_ends_at.isoformat() if self.trial_ends_at else None,
            "subscription_ends_at": self.subscription_ends_at.isoformat() if self.subscription_ends_at else None,
            "settings": self.settings,
            "max_documents": self.max_documents,
            "max_users": self.max_users,
            "max_storage_mb": self.max_storage_mb,
            "document_count": self.document_count,
            "user_count": self.user_count,
            "storage_used_mb": self.storage_used_mb,
            "total_messages": self.total_messages,
            "is_active": self.is_active,
            "is_trial": self.is_trial,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
