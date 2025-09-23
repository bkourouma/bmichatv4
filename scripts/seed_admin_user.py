#!/usr/bin/env python3
"""
Seed a default system admin user.
Usage:
  python scripts/seed_admin_user.py <username> <email> <first> <last> <password>
"""

import sys
from uuid import uuid4
from sqlalchemy.orm import Session

from app.core.database import sync_engine
from app.models.admin_user import AdminUser
from app.core.security import hash_password


def main():
    if len(sys.argv) != 6:
        print("Usage: python scripts/seed_admin_user.py <username> <email> <first> <last> <password>")
        sys.exit(1)

    username, email, first, last, password = sys.argv[1:]

    with Session(sync_engine) as s:
        existing = s.query(AdminUser).filter((AdminUser.username == username) | (AdminUser.email == email)).first()
        if existing:
            print("Admin user already exists. Exiting.")
            return
        user = AdminUser(
            id=str(uuid4()),
            username=username,
            email=email,
            first_name=first,
            last_name=last,
            password_hash=hash_password(password),
            is_super_admin=True,
            is_active=True,
        )
        s.add(user)
        s.commit()
        print("✅ Admin user created:", user.username)


if __name__ == "__main__":
    main()

