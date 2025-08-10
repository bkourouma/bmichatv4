# 🔧 Manual CORS Fix Commands

Execute these commands on your server to fix the CORS issue:

## Step 1: Connect to your server
```bash
ssh root@147.93.44.169
```

## Step 2: Check current CORS configuration
```bash
# Check for multiple CORS headers
grep -r "Access-Control-Allow-Origin" /etc/nginx/sites-available/

# Check current nginx configuration
cat /etc/nginx/sites-available/bmi-chat
```

## Step 3: Backup current configuration
```bash
# Create backup
sudo cp /etc/nginx/sites-available/bmi-chat /etc/nginx/sites-available/bmi-chat.backup.$(date +%Y%m%d_%H%M%S)
```

## Step 4: Fix the nginx configuration
```bash
# Edit the nginx configuration file
sudo nano /etc/nginx/sites-available/bmi-chat
```

**Find and replace** the conflicting CORS headers. Look for these lines and replace them:

### Replace this (conflicting CORS headers):
```nginx
# Remove or comment out these lines:
add_header 'Access-Control-Allow-Origin' '*' always;
add_header Access-Control-Allow-Origin "https://bmi.engage-360.net" always;
```

### With this (proper CORS configuration for any origin):
```nginx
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
```

## Step 5: Test nginx configuration
```bash
# Test if the configuration is valid
sudo nginx -t
```

## Step 6: Reload nginx
```bash
# Reload nginx to apply changes
sudo systemctl reload nginx
```

## Step 7: Test the widget endpoint
```bash
# Test CORS headers
curl -I -H "Origin: https://anywebsite.com" https://bmi.engage-360.net/widget/chat
```

## Step 8: Verify the fix
1. Open your browser developer tools
2. Navigate to your widget demo page
3. Check the Network tab for CORS errors
4. The widget should now work without CORS issues

## Alternative: Quick fix script
If you prefer to run a script, you can use:

```bash
# Make the script executable
chmod +x fix-cors-widget.sh

# Run the script
./fix-cors-widget.sh
```

## Troubleshooting
If you still see CORS issues:

1. **Check for duplicate headers:**
   ```bash
   grep -r "Access-Control-Allow-Origin" /etc/nginx/
   ```

2. **Check nginx error logs:**
   ```bash
   sudo tail -f /var/log/nginx/error.log
   ```

3. **Restart nginx completely:**
   ```bash
   sudo systemctl restart nginx
   ```

4. **Verify the widget endpoint is working:**
   ```bash
   curl -v https://bmi.engage-360.net/widget/chat
   ```

## 🔑 Key Changes for Multi-Website Support

- **`Access-Control-Allow-Origin "*"`** - Allows the widget to be embedded on any website
- **`Access-Control-Allow-Credentials "false"`** - Required when using wildcard origin for security
- **Single header definition** - Prevents the duplicate header error you were experiencing
- **Proper preflight handling** - Ensures OPTIONS requests work correctly
