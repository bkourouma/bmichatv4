#!/usr/bin/env python3
"""
Setup demo accounts for testing:
- 1 System Admin
- 2 Tenants with Tenant Admins
"""

import sys
import os
sys.path.insert(0, os.getcwd())

from uuid import uuid4
from sqlalchemy.orm import Session
from app.core.database import sync_engine
from app.models.admin_user import AdminUser
from app.models.tenant import Tenant, TenantPlan, TenantStatus
from app.core.security import hash_password
from datetime import datetime, timedelta


def create_admin_user(session: Session):
    """Create system admin user."""
    username = "admin"
    email = "admin@bmichat.com"
    password = "Admin123!"
    
    # Check if admin already exists
    existing = session.query(AdminUser).filter(
        (AdminUser.username == username) | (AdminUser.email == email)
    ).first()
    
    if existing:
        print(f"✅ Admin user '{username}' already exists")
        return existing
    
    admin = AdminUser(
        id=str(uuid4()),
        username=username,
        email=email,
        first_name="System",
        last_name="Administrator",
        password_hash=hash_password(password),
        is_super_admin=True,
        is_active=True,
    )
    
    session.add(admin)
    session.commit()
    print(f"✅ Created admin user: {username} / {password}")
    return admin


def create_tenant(session: Session, name: str, slug: str, admin_username: str, admin_email: str, admin_password: str):
    """Create tenant with admin."""
    # Check if tenant already exists
    existing = session.query(Tenant).filter(
        (Tenant.slug == slug) | (Tenant.name == name)
    ).first()
    
    if existing:
        print(f"✅ Tenant '{name}' already exists")
        return existing
    
    # Generate API key
    api_key = f"bmi_{slug}_{str(uuid4()).replace('-', '')[:16]}"
    
    tenant = Tenant(
        id=str(uuid4()),
        name=name,
        slug=slug,
        description=f"Demo tenant for {name}",
        contact_email=admin_email,
        contact_name=f"{name} Administrator",
        status=TenantStatus.ACTIVE,
        plan=TenantPlan.PROFESSIONAL,
        trial_ends_at=datetime.utcnow() + timedelta(days=30),
        api_key=api_key,
        max_documents=1000,
        max_users=100,
        max_storage_mb=5000,  # 5GB
        is_active=True,
        is_trial=False,
        # Tenant admin credentials
        admin_user_id=str(uuid4()),
        admin_username=admin_username,
        admin_email=admin_email,
        admin_first_name=name.split()[0],
        admin_last_name="Admin",
        admin_password_hash=hash_password(admin_password),
    )
    
    session.add(tenant)
    session.commit()
    print(f"✅ Created tenant: {name} ({slug})")
    print(f"   Admin: {admin_username} / {admin_password}")
    print(f"   API Key: {api_key}")
    return tenant


def main():
    """Setup demo accounts."""
    print("🚀 Setting up demo accounts...")
    
    with Session(sync_engine) as session:
        # Create system admin
        admin = create_admin_user(session)
        
        # Create tenants
        imhotep = create_tenant(
            session,
            name="Imhotep Academy",
            slug="imhotep",
            admin_username="imhotep.admin",
            admin_email="admin@imhotep-academy.com",
            admin_password="Imhotep123!"
        )
        
        exco = create_tenant(
            session,
            name="Exco ECA",
            slug="exco",
            admin_username="exco.admin", 
            admin_email="admin@exco-eca.com",
            admin_password="Exco123!"
        )
        
        print("\n🎉 Demo accounts setup complete!")
        print("\n📋 Login Credentials:")
        print("=" * 50)
        print("SYSTEM ADMIN:")
        print("  Username: admin")
        print("  Password: Admin123!")
        print()
        print("IMHOTEP ACADEMY (Tenant Admin):")
        print("  Tenant: imhotep")
        print("  Username: imhotep.admin")
        print("  Password: Imhotep123!")
        print()
        print("EXCO ECA (Tenant Admin):")
        print("  Tenant: exco")
        print("  Username: exco.admin")
        print("  Password: Exco123!")
        print("=" * 50)


if __name__ == "__main__":
    main()
