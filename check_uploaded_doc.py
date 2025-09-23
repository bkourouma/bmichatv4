#!/usr/bin/env python3
"""
Check uploaded document status.
"""

import sqlite3

def check_documents():
    try:
        conn = sqlite3.connect('data/sqlite/bmi.db')
        cursor = conn.cursor()
        
        # Check all documents
        cursor.execute('SELECT id, tenant_id, original_filename, status, chunk_count FROM documents ORDER BY created_at DESC LIMIT 10')
        docs = cursor.fetchall()
        
        if docs:
            print('Recent documents:')
            for doc_id, tenant_id, filename, status, chunk_count in docs:
                print(f'  - {filename}')
                print(f'    ID: {doc_id}')
                print(f'    Tenant: {tenant_id}')
                print(f'    Status: {status}')
                print(f'    Chunks: {chunk_count}')
                print()
        else:
            print('No documents found')
        
        # Check specifically for test document
        cursor.execute('SELECT id, tenant_id, original_filename, status, chunk_count FROM documents WHERE original_filename = ?', ('test_eca_document.txt',))
        test_doc = cursor.fetchone()
        
        if test_doc:
            doc_id, tenant_id, filename, status, chunk_count = test_doc
            print(f'Test ECA document found:')
            print(f'  ID: {doc_id}')
            print(f'  Tenant: {tenant_id}')
            print(f'  Status: {status}')
            print(f'  Chunks: {chunk_count}')
        else:
            print('Test ECA document not found')
        
        conn.close()
        
    except Exception as e:
        print(f'Error: {e}')

if __name__ == "__main__":
    check_documents()
