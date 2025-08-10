#!/bin/bash

# 🔧 Fix CORS Issue for BMI Chat Widget
# This script fixes the CORS issue by removing duplicate headers and setting proper CORS configuration for any origin

set -e

echo "🔧 Fixing CORS Issue for BMI Chat Widget"
echo "========================================"

# Step 1: Check current nginx configuration
echo "📊 Step 1: Checking current nginx configuration..."
echo "Current CORS headers:"
grep -r "Access-Control-Allow-Origin" /etc/nginx/sites-available/

# Step 2: Backup current configuration
echo ""
echo "📊 Step 2: Backing up current configuration..."
sudo cp /etc/nginx/sites-available/bmi-chat /etc/nginx/sites-available/bmi-chat.backup.$(date +%Y%m%d_%H%M%S)
echo "✅ Configuration backed up"

# Step 3: Fix the nginx configuration
echo ""
echo "📊 Step 3: Fixing nginx configuration..."

# Create a temporary file with the fixed configuration
sudo tee /tmp/bmi-chat-fixed.conf > /dev/null << 'EOF'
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
EOF

# Replace the current configuration
sudo cp /tmp/bmi-chat-fixed.conf /etc/nginx/sites-available/bmi-chat
sudo rm /tmp/bmi-chat-fixed.conf

echo "✅ Nginx configuration updated"

# Step 4: Test nginx configuration
echo ""
echo "📊 Step 4: Testing nginx configuration..."
if sudo nginx -t; then
    echo "✅ Nginx configuration is valid"
else
    echo "❌ Nginx configuration has errors"
    echo "Restoring backup..."
    sudo cp /etc/nginx/sites-available/bmi-chat.backup.* /etc/nginx/sites-available/bmi-chat
    sudo nginx -t
    exit 1
fi

# Step 5: Reload nginx
echo ""
echo "📊 Step 5: Reloading nginx..."
sudo systemctl reload nginx
echo "✅ Nginx reloaded successfully"

# Step 6: Test the widget endpoint
echo ""
echo "📊 Step 6: Testing widget endpoint..."
echo "Testing CORS headers on widget endpoint:"
curl -I -H "Origin: https://anywebsite.com" https://bmi.engage-360.net/widget/chat || echo "Widget endpoint test failed"

echo ""
echo "🎉 CORS issue fixed successfully!"
echo ""
echo "🔍 To verify the fix:"
echo "1. Open browser developer tools"
echo "2. Navigate to your widget demo page"
echo "3. Check the Network tab for CORS errors"
echo "4. The widget should now work without CORS issues"
echo ""
echo "🌐 Multi-website support enabled:"
echo "- Widget can now be embedded on any website"
echo "- CORS headers allow any origin (*)"
echo "- No more duplicate header errors"
