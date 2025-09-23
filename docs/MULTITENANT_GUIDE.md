# 🏢 BMI Chat Multi-Tenant Guide

BMI Chat now supports multi-tenancy, allowing multiple organizations to use the same application instance while keeping their data completely isolated.

## 🎯 Overview

The multi-tenant architecture uses **database-level tenant isolation** with tenant IDs rather than subdomain-based separation. This approach provides:

- ✅ **Complete Data Isolation**: Each tenant's data is completely separated
- ✅ **Cost Effective**: Single application instance serves multiple tenants
- ✅ **Scalable**: Easy to onboard new tenants
- ✅ **Secure**: Tenant authentication via API keys
- ✅ **Flexible**: Per-tenant configuration and limits

## 🏗️ Architecture

### Database Structure

Each tenant has:
- **Unique tenant ID**: UUID-based identifier
- **API Key**: For authentication and access control
- **Usage Limits**: Documents, users, storage quotas
- **Configuration**: Tenant-specific settings

### Data Isolation

All data tables include a `tenant_id` column:
- `tenants` - Tenant information and configuration
- `users` - User accounts (scoped to tenant)
- `documents` - Uploaded documents (scoped to tenant)
- `document_chunks` - Document chunks (scoped to tenant)
- `chat_sessions` - Chat sessions (scoped to tenant)
- `chat_messages` - Chat messages (scoped to tenant)

### Vector Database Isolation

ChromaDB collections are tenant-specific:
- Each tenant gets a separate collection: `tenant_{tenant_id}`
- Vector searches are automatically scoped to tenant data
- No cross-tenant data leakage possible

## 🚀 Getting Started

### 1. Migration from Single-Tenant

If you have an existing single-tenant installation:

```bash
# 1. Backup your database
cp data/sqlite/bmi.db data/sqlite/bmi.db.backup

# 2. Run migration script
python scripts/migrate_to_multitenant.py

# 3. Deploy the multi-tenant version
docker-compose up -d --build
```

### 2. Fresh Multi-Tenant Installation

For new installations, the system will automatically create the tenant table structure.

## 👥 Tenant Management

### Creating a New Tenant

```bash
# Create a basic tenant
python scripts/create_tenant.py create \
  --name "Acme Corporation" \
  --email "admin@acme.com" \
  --plan "professional"

# Create with custom limits
python scripts/create_tenant.py create \
  --name "Enterprise Client" \
  --email "admin@enterprise.com" \
  --plan "enterprise" \
  --max-documents 5000 \
  --max-users 50000 \
  --max-storage-mb 50000
```

### Listing Tenants

```bash
python scripts/create_tenant.py list
```

### Tenant Plans

| Plan | Documents | Users | Storage | Price |
|------|-----------|-------|---------|-------|
| Free | 10 | 100 | 100 MB | Free |
| Basic | 100 | 1,000 | 1 GB | $29/month |
| Professional | 1,000 | 10,000 | 10 GB | $99/month |
| Enterprise | 10,000 | 100,000 | 100 GB | Custom |

## 🔐 Authentication

### API Key Authentication

Tenants authenticate using API keys in three ways:

#### 1. Authorization Header (Recommended)
```bash
curl -H "Authorization: Bearer bmi_abc123..." \
  https://your-domain.com/api/chat
```

#### 2. Custom Header
```bash
curl -H "X-Tenant-API-Key: bmi_abc123..." \
  https://your-domain.com/api/chat
```

#### 3. Query Parameter
```bash
curl "https://your-domain.com/api/chat?api_key=bmi_abc123..."
```

### Widget Authentication

For embeddable widgets, include the API key in the widget configuration:

```html
<script>
(function() {
    var script = document.createElement('script');
    script.src = 'https://your-domain.com/widget/chat-widget.js';
    script.setAttribute('data-api-url', 'https://your-domain.com');
    script.setAttribute('data-api-key', 'bmi_abc123...');
    script.setAttribute('data-position', 'right');
    script.async = true;
    document.head.appendChild(script);
})();
</script>
```

## 📊 Tenant Management API

### Get Current Tenant Info
```bash
GET /api/tenants/me
Authorization: Bearer {api_key}
```

### Update Tenant Info
```bash
PUT /api/tenants/me
Authorization: Bearer {api_key}
Content-Type: application/json

{
  "name": "Updated Company Name",
  "contact_email": "new-admin@company.com",
  "description": "Updated description"
}
```

### Get Tenant Statistics
```bash
GET /api/tenants/me/stats
Authorization: Bearer {api_key}
```

### Regenerate API Key
```bash
POST /api/tenants/me/regenerate-api-key
Authorization: Bearer {api_key}
```

## 🔧 Configuration

### Environment Variables

Add these to your `.env` file:

```bash
# Multi-tenant settings
ENABLE_MULTITENANT=true
DEFAULT_TENANT_SLUG=default

# Security
SECRET_KEY=your_secret_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### Tenant Settings

Each tenant can have custom settings stored in the `settings` JSON field:

```json
{
  "branding": {
    "company_name": "Acme Corp",
    "logo_url": "https://acme.com/logo.png",
    "primary_color": "#0056b3"
  },
  "features": {
    "enable_analytics": true,
    "enable_export": false,
    "max_file_size_mb": 50
  },
  "ai_settings": {
    "model": "gpt-4o",
    "temperature": 0.1,
    "max_tokens": 2000
  }
}
```

## 🚦 Usage Limits and Monitoring

### Automatic Limit Enforcement

The system automatically enforces tenant limits:

- **Document uploads** are blocked when limit is reached
- **User creation** is blocked when limit is reached  
- **Storage usage** is tracked and enforced
- **API rate limiting** per tenant

### Monitoring Usage

```bash
# Check tenant usage
curl -H "Authorization: Bearer {api_key}" \
  https://your-domain.com/api/tenants/me/stats
```

Response:
```json
{
  "tenant_id": "uuid",
  "tenant_name": "Acme Corp",
  "document_count": 45,
  "user_count": 123,
  "storage_used_mb": 567,
  "total_messages": 1234,
  "limits": {
    "documents": true,
    "users": true,
    "storage": true,
    "active": true
  },
  "usage_percentage": {
    "documents": 45.0,
    "users": 12.3,
    "storage": 56.7
  }
}
```

## 🔒 Security Considerations

### Data Isolation

- All database queries include tenant filtering
- Vector searches are scoped to tenant collections
- File uploads are stored in tenant-specific directories
- API endpoints validate tenant access

### API Key Security

- API keys are generated with cryptographically secure random data
- Keys are hashed before storage (when applicable)
- Keys can be regenerated if compromised
- Keys have usage tracking for monitoring

### Access Control

- No cross-tenant data access possible
- Tenant middleware validates all requests
- Failed authentication is logged
- Rate limiting prevents abuse

## 🚀 Deployment

### Docker Deployment

The multi-tenant version uses the same Docker setup:

```bash
# Development
docker-compose up -d --build

# Production
docker-compose -f docker-compose.production.yml up -d --build
```

### Environment-Specific Configuration

#### Development
```bash
ENVIRONMENT=development
DEBUG=true
CORS_ORIGINS=["http://localhost:3003"]
```

#### Production
```bash
ENVIRONMENT=production
DEBUG=false
CORS_ORIGINS=["https://your-domain.com"]
```

## 📈 Scaling Considerations

### Database Performance

- Tenant ID indexes are automatically created
- Consider partitioning for very large datasets
- Monitor query performance with tenant filtering

### Vector Database Scaling

- Each tenant has a separate ChromaDB collection
- Collections are created on-demand
- Consider collection size limits for performance

### Application Scaling

- Stateless design allows horizontal scaling
- Tenant context is request-scoped
- No shared state between tenants

## 🔧 Troubleshooting

### Common Issues

#### 1. Migration Fails
```bash
# Check database permissions
ls -la data/sqlite/

# Verify backup exists
ls -la data/sqlite/*.backup*

# Re-run migration with verbose logging
python scripts/migrate_to_multitenant.py --verbose
```

#### 2. API Key Not Working
```bash
# Verify API key format
echo "API key should start with 'bmi_'"

# Check tenant status
python scripts/create_tenant.py list

# Regenerate API key if needed
curl -X POST -H "Authorization: Bearer {old_key}" \
  https://your-domain.com/api/tenants/me/regenerate-api-key
```

#### 3. Data Not Isolated
```bash
# Verify tenant_id columns exist
sqlite3 data/sqlite/bmi.db ".schema users"

# Check data migration
sqlite3 data/sqlite/bmi.db "SELECT COUNT(*) FROM users WHERE tenant_id IS NULL;"
```

## 📚 API Reference

See the updated API documentation at `/docs` when running the application with `DEBUG=true`.

## 🆘 Support

For multi-tenant setup assistance:

1. Check the logs: `docker-compose logs backend`
2. Verify configuration: Review `.env` file
3. Test API endpoints: Use the `/docs` interface
4. Contact support: Include tenant ID and error details
