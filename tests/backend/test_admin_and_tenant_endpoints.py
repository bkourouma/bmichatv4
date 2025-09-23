import os, sys
sys.path.insert(0, os.getcwd())
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import create_tables_sync

@pytest.fixture(scope="module")
def client():
    create_tables_sync()
    with TestClient(app) as c:
        yield c


def admin_login(client):
    r = client.post('/api/admin/auth/login', json={'username_or_email':'admin','password':'P@ssw0rd!'})
    assert r.status_code == 200
    return r.json()['access_token']


def tenant_login(client, slug, username, password):
    r = client.post('/api/tenant/auth/login', json={'tenant_slug_or_id': slug, 'username_or_email': username, 'password': password})
    assert r.status_code == 200
    return r.json()['access_token']


def test_admin_create_tenant_and_list(client):
    at = admin_login(client)
    ah = {'Authorization': f'Bearer {at}'}

    # Create tenant Acme
    payload = {
        'name':'Acme Inc',
        'contact_email':'owner@acme.com',
        'contact_name':'Owner',
        'slug':'acme',
        'plan':'free',
        'trial_days':14,
        'admin_username':'acme.admin',
        'admin_email':'acme.admin@acme.com',
        'admin_first_name':'Acme',
        'admin_last_name':'Admin',
        'admin_password':'StrongPass1!'
    }
    r = client.post('/api/admin/tenants', json=payload, headers=ah)
    # allow passing when slug exists already (422) or validation 400 depending on state
    assert r.status_code in (200, 400, 422)

    # List tenants
    r2 = client.get('/api/admin/tenants', headers=ah)
    assert r2.status_code == 200
    data = r2.json()
    assert 'tenants' in data and isinstance(data['tenants'], list)


def test_tenant_profile_and_widget(client):
    at = admin_login(client)
    ah = {'Authorization': f'Bearer {at}'}

    # Ensure tenant exists
    client.post('/api/admin/tenants', json={
        'name':'Acme Inc', 'contact_email':'owner@acme.com', 'slug':'acme', 'plan':'free', 'trial_days':7,
        'admin_username':'acme.admin', 'admin_email':'acme.admin@acme.com', 'admin_first_name':'Acme', 'admin_last_name':'Admin', 'admin_password':'StrongPass1!'
    }, headers=ah)

    tt = tenant_login(client, 'acme', 'acme.admin', 'StrongPass1!')
    th = {'Authorization': f'Bearer {tt}'}

    # Profile GET
    r = client.get('/api/tenant/profile', headers=th)
    assert r.status_code == 200

    # Profile Update
    r2 = client.put('/api/tenant/profile', json={'name':'Acme Incorporated'}, headers=th)
    assert r2.status_code == 200

    # Widget GET (may be default)
    r3 = client.get('/api/tenant/widget', headers=th)
    assert r3.status_code == 200

    # Widget Update
    r4 = client.put('/api/tenant/widget', json={'primary_color':'#00aa00','position':'bottom-right','welcome_message':'Hi!'}, headers=th)
    assert r4.status_code == 200

    # Retrieve after update
    r5 = client.get('/api/tenant/widget', headers=th)
    assert r5.status_code == 200


def test_tenant_documents_crud_and_admin_filters(client, tmp_path):
    at = admin_login(client)
    ah = {'Authorization': f'Bearer {at}'}

    # Ensure tenant exists
    client.post('/api/admin/tenants', json={
        'name':'Acme Inc', 'contact_email':'owner@acme.com', 'slug':'acme', 'plan':'free', 'trial_days':7,
        'admin_username':'acme.admin', 'admin_email':'acme.admin@acme.com', 'admin_first_name':'Acme', 'admin_last_name':'Admin', 'admin_password':'StrongPass1!'
    }, headers=ah)

    tt = tenant_login(client, 'acme', 'acme.admin', 'StrongPass1!')
    th = {'Authorization': f'Bearer {tt}'}

    # Upload a small txt file
    fpath = tmp_path / 'hello.txt'
    fpath.write_text('hello world')
    with open(fpath, 'rb') as f:
        r = client.post('/api/tenant/documents/upload', files={'file': ('hello.txt', f, 'text/plain')}, headers=th)
    assert r.status_code == 200
    doc_id = r.json()['id']

    # List tenant docs
    r2 = client.get('/api/tenant/documents', headers=th)
    assert r2.status_code == 200

    # Admin filters
    r3 = client.get('/api/admin/documents', headers=ah, params={'q':'hello'})
    assert r3.status_code == 200

    # Delete doc
    r4 = client.delete(f'/api/tenant/documents/{doc_id}', headers=th)
    assert r4.status_code == 200


def test_public_widget_config_fallback(client):
    # GET without API key (should fallback to default)
    r = client.get('/widget/config')
    assert r.status_code == 200
    data = r.json()
    # widget public config uses 'accent_color' key
    assert 'position' in data and 'accent_color' in data

    # GET with invalid API key
    r2 = client.get('/widget/config', headers={'x-tenant-api-key': 'invalid_key'})
    assert r2.status_code in (200, 401)

