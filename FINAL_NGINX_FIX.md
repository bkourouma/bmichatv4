# 🔧 Final Nginx Fix - Override Backend CORS Headers

## 🎯 The Issue

Your FastAPI backend is adding CORS headers with `allow_credentials=true`, while nginx is adding CORS headers with `allow_credentials=false`. This creates conflicts.

## 🚀 The Solution

Update your nginx configuration to **override** the backend CORS headers using `proxy_hide_header`.

## 📝 Updated Nginx Configuration

Replace your current nginx configuration with this:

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

    # Widget API - FIXED: Override backend CORS headers
    location /widget/ {
        proxy_pass http://localhost:3006/widget/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        # Remove backend CORS headers (override them)
        proxy_hide_header Access-Control-Allow-Origin;
        proxy_hide_header Access-Control-Allow-Credentials;
        proxy_hide_header Access-Control-Allow-Methods;
        proxy_hide_header Access-Control-Allow-Headers;
        
        # Add our own CORS headers for widget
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

## 🚀 Installation Commands

### Step 1: Backup current configuration
```bash
sudo cp /etc/nginx/sites-available/bmi-chat /etc/nginx/sites-available/bmi-chat.backup.$(date +%Y%m%d_%H%M%S)
```

### Step 2: Update nginx configuration
```bash
sudo nano /etc/nginx/sites-available/bmi-chat
```

**Replace the entire content with the configuration above**

### Step 3: Test and reload
```bash
# Test nginx configuration
sudo nginx -t

# Reload nginx
sudo systemctl reload nginx
```

### Step 4: Test the fix
```bash
# Test CORS headers
curl -I -H "Origin: https://anywebsite.com" https://bmi.engage-360.net/widget/chat
```

## 🎯 Key Changes Made

1. **Added `proxy_hide_header` directives** - Remove backend CORS headers
2. **Override with nginx CORS headers** - Ensure consistent headers
3. **Fixed credentials conflict** - Use `false` for wildcard origin
4. **Proper preflight handling** - Handle OPTIONS requests correctly

## 🎉 Expected Result

After applying this fix, you should see:

```bash
$ curl -I -H "Origin: https://anywebsite.com" https://bmi.engage-360.net/widget/chat
HTTP/2 405 
server: nginx/1.24.0 (Ubuntu)
date: Sat, 09 Aug 2025 19:15:00 GMT
content-type: application/json
content-length: 31
allow: POST
access-control-allow-origin: *
access-control-allow-methods: GET, POST, PUT, DELETE, OPTIONS
access-control-allow-headers: Content-Type, Authorization, X-Requested-With
access-control-allow-credentials: false
```

**Notice:**
- ✅ Only **one** `access-control-allow-origin: *` header
- ✅ Only **one** `access-control-allow-credentials: false` header
- ✅ No more duplicate or conflicting headers

## 🏆 Success!

Your BMI Chat Widget will now work perfectly on any website without CORS errors!
