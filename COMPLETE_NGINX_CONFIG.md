# 🔧 Complete Nginx Configuration for BMI Chat

## 📁 File Location
```bash
/etc/nginx/sites-available/bmi-chat
```

## 📝 Complete Configuration

```nginx
# BMI Chat Configuration with SSL
server {
    listen 80;
    server_name bmi.engage-360.net www.bmi.engage-360.net;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name bmi.engage-360.net www.bmi.engage-360.net;

    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/bmi.engage-360.net/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/bmi.engage-360.net/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;

    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # Frontend (React app)
    location / {
        proxy_pass http://localhost:8095;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Backend API
    location /api/ {
        proxy_pass http://localhost:3006/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Widget API - FIXED: Proper CORS configuration for any origin
    location /widget/ {
        proxy_pass http://localhost:3006/widget/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        # CORS headers for widget - FIXED: Allow any origin (for multiple websites)
        add_header Access-Control-Allow-Origin "*" always;
        add_header Access-Control-Allow-Methods "GET, POST, PUT, DELETE, OPTIONS" always;
        add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-Requested-With" always;
        add_header Access-Control-Allow-Credentials "false" always;

        # Handle preflight requests
        if ($request_method = 'OPTIONS') {
            add_header Access-Control-Allow-Origin "*" always;
            add_header Access-Control-Allow-Methods "GET, POST, PUT, DELETE, OPTIONS" always;
            add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-Requested-With" always;
            add_header Access-Control-Allow-Credentials "false" always;
            add_header Content-Type "text/plain charset=UTF-8";
            add_header Content-Length 0;
            return 204;
        }
    }

    # Health check
    location /health {
        proxy_pass http://localhost:3006/health;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        access_log off;
    }

    # API documentation
    location /docs {
        proxy_pass http://localhost:3006/docs;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Compression Gzip
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types text/plain text/css text/xml text/javascript application/json application/javascript application/xml+rss application/atom+xml image/svg+xml;
}
```

## 🚀 Quick Installation Commands

### Step 1: Backup current config
```bash
sudo cp /etc/nginx/sites-available/bmi-chat /etc/nginx/sites-available/bmi-chat.backup.$(date +%Y%m%d_%H%M%S)
```

### Step 2: Replace entire configuration
```bash
sudo nano /etc/nginx/sites-available/bmi-chat
```

**Delete everything in the file and paste the complete configuration above**

### Step 3: Test and reload
```bash
# Test configuration
sudo nginx -t

# Reload nginx
sudo systemctl reload nginx
```

### Step 4: Test the fix
```bash
# Test CORS headers
curl -I -H "Origin: https://anywebsite.com" https://bmi.engage-360.net/widget/chat
```

## 🔑 Key Features

- ✅ **SSL/HTTPS enabled** with modern security
- ✅ **CORS fixed** - No more duplicate headers
- ✅ **Multi-website widget support** - Works on any domain
- ✅ **Proper proxy configuration** for all services
- ✅ **Security headers** for protection
- ✅ **Gzip compression** for performance
- ✅ **Health check endpoint** for monitoring

## 🌐 What This Enables

- **Frontend**: Served from `localhost:8095`
- **Backend API**: Proxied from `localhost:3006`
- **Widget API**: CORS-enabled for any website
- **Health monitoring**: `/health` endpoint
- **API docs**: `/docs` endpoint
- **SSL redirect**: HTTP → HTTPS automatic

## 📋 Port Requirements

Make sure these services are running:
- **Frontend**: Port 8095
- **Backend**: Port 3006
- **SSL**: Port 443 (HTTPS)
- **HTTP**: Port 80 (redirects to HTTPS)
