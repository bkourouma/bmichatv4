#!/usr/bin/env python3
"""
Simple database check script.
"""

import sqlite3
import os

def check_database():
    db_path = 'data/sqlite/bmi.db'
    
    if not os.path.exists(db_path):
        print(f"Database file not found: {db_path}")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        print(f'Database: {db_path}')
        print(f'Tables found: {len(tables)}')
        for table in tables:
            print(f'  - {table[0]}')
        print()
        
        # Check tenants if table exists
        table_names = [t[0] for t in tables]
        if 'tenants' in table_names:
            cursor.execute('SELECT COUNT(*) FROM tenants')
            count = cursor.fetchone()[0]
            print(f'Tenants: {count}')
            
            if count > 0:
                cursor.execute('SELECT id, name, api_key FROM tenants LIMIT 3')
                tenants = cursor.fetchall()
                for tenant_id, name, api_key in tenants:
                    print(f'  - {name} (ID: {tenant_id}, API: {api_key[:20]}...)')
            print()
        
        # Check documents if table exists
        if 'documents' in table_names:
            cursor.execute('SELECT COUNT(*) FROM documents')
            count = cursor.fetchone()[0]
            print(f'Documents: {count}')
            
            if count > 0:
                cursor.execute('SELECT id, tenant_id, original_filename, status FROM documents LIMIT 5')
                docs = cursor.fetchall()
                for doc_id, tenant_id, filename, status in docs:
                    print(f'  - {filename} (tenant: {tenant_id}, status: {status})')
            print()
        
        conn.close()
        
    except Exception as e:
        print(f'Error: {e}')

if __name__ == "__main__":
    check_database()
