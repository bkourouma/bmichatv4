#!/usr/bin/env python3
"""
Migration: Phase 1 for Admin/Tenant Admin roles and Widget Configs.
- Creates new tables: admin_users, widget_configurations, user_activity_logs
- Adds tenant admin columns to tenants
- Adds active_widget_config_id to tenants

Idempotent: safe to re-run.
"""

import sqlite3
from pathlib import Path
from loguru import logger

import sys, os
sys.path.insert(0, os.getcwd())
from app.config import settings
from app.models import (  # noqa: F401
    AdminUser,
    WidgetConfiguration,
    UserActivityLog,
)
from app.core.database import sync_engine
from app.models.base import Base


TENANT_NEW_COLUMNS = [
    ("admin_user_id", "TEXT"),
    ("admin_username", "VARCHAR(100)"),
    ("admin_email", "VARCHAR(255)"),
    ("admin_first_name", "VARCHAR(100)"),
    ("admin_last_name", "VARCHAR(100)"),
    ("admin_password_hash", "VARCHAR(255)"),
    ("admin_last_login", "DATETIME"),
    ("active_widget_config_id", "TEXT"),
]


def column_exists(cur: sqlite3.Cursor, table: str, column: str) -> bool:
    cur.execute(f"PRAGMA table_info({table})")
    cols = [row[1] for row in cur.fetchall()]
    return column in cols


def ensure_tenant_columns(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    for col, type_decl in TENANT_NEW_COLUMNS:
        if not column_exists(cur, "tenants", col):
            logger.info(f"Adding column tenants.{col}")
            cur.execute(f"ALTER TABLE tenants ADD COLUMN {col} {type_decl}")
    conn.commit()


def ensure_tables() -> None:
    # Create any missing tables from SQLAlchemy models
    Base.metadata.create_all(bind=sync_engine, checkfirst=True)


def main() -> None:
    db_path = Path(settings.db_sqlite_path)
    logger.info(f"Running Phase 1 migration on DB: {db_path}")

    ensure_tables()

    with sqlite3.connect(db_path) as conn:
        ensure_tenant_columns(conn)

    logger.info("✅ Phase 1 migration complete")


if __name__ == "__main__":
    main()

