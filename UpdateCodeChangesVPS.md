# 🔄 VPS Update Guide - Code Changes

## 🎯 Overview

This guide provides step-by-step instructions for updating your VPS when code changes occur in the BMI Chat application. This process ensures your production environment stays synchronized with your latest code changes.

## 📋 Prerequisites

- SSH access to your VPS (`root@147.93.44.169`)
- Git repository access
- Basic knowledge of Linux commands
- Understanding of your application architecture

## 🚀 Step-by-Step Update Process

### Step 1: Connect to VPS

```bash
# Connect to your VPS
ssh root@147.93.44.169

# Verify you're on the correct server
hostname
pwd
```

### Step 2: Navigate to Application Directory

```bash
# Navigate to your application directory
cd /path/to/your/bmichat

# Verify current directory
ls -la
```

### Step 3: Backup Current State

```bash
# Create a backup of current state
cp -r /path/to/your/bmichat /path/to/your/bmichat.backup.$(date +%Y%m%d_%H%M%S)

# Or if using git, create a backup branch
git checkout -b backup-$(date +%Y%m%d_%H%M%S)
git checkout main
```

### Step 4: Pull Latest Code Changes

```bash
# Pull latest changes from git repository
git fetch origin
git pull origin main

# Verify the changes
git log --oneline -5
git status
```

### Step 5: Update Dependencies

#### Backend Dependencies (Python/FastAPI)

```bash
# Navigate to backend directory
cd /path/to/your/bmichat

# Update Python dependencies
pip install -r requirements.txt --upgrade

# Or if using Poetry
poetry install
poetry update
```

#### Frontend Dependencies (Node.js/React)

```bash
# Navigate to frontend directory
cd /path/to/your/bmichat/frontend

# Install/update Node.js dependencies
npm install
npm update

# Build frontend for production
npm run build
```

### Step 6: Update Environment Variables

```bash
# Check if environment variables need updating
diff .env.example .env

# Update environment variables if needed
nano .env

# Or copy from production environment file
cp env.production .env
```

### Step 7: Database Migrations (if applicable)

```bash
# Run database migrations
cd /path/to/your/bmichat

# If using Alembic
alembic upgrade head

# Or run custom migration scripts
python scripts/migrate_database.py
```

### Step 8: Restart Services

#### Option A: Using Systemd Services

```bash
# Restart backend service
sudo systemctl restart bmi-backend

# Restart frontend service (if running as service)
sudo systemctl restart bmi-frontend

# Check service status
sudo systemctl status bmi-backend
sudo systemctl status bmi-frontend
```

#### Option B: Using Docker Compose

```bash
# Navigate to docker directory
cd /path/to/your/bmichat/deployment/docker

# Stop current containers
docker-compose down

# Rebuild and start containers
docker-compose up -d --build

# Check container status
docker-compose ps
```

#### Option C: Manual Process Management

```bash
# Stop current processes
pkill -f "python.*main.py"
pkill -f "node.*server"

# Start backend
cd /path/to/your/bmichat
nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 3006 &

# Start frontend (if needed)
cd /path/to/your/bmichat/frontend
nohup npm start &
```

### Step 9: Reload Nginx Configuration

```bash
# Test nginx configuration
sudo nginx -t

# Reload nginx
sudo systemctl reload nginx

# Check nginx status
sudo systemctl status nginx
```

### Step 10: Verify Application Health

```bash
# Check if services are running
ps aux | grep -E "(python|node|nginx)"

# Test backend health
curl -f https://bmi.engage-360.net/health

# Test frontend
curl -f https://bmi.engage-360.net

# Test widget endpoint
curl -f https://bmi.engage-360.net/widget/chat
```

### Step 11: Monitor Logs

```bash
# Monitor backend logs
tail -f /path/to/your/bmichat/logs/app.log

# Monitor nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log

# Monitor system logs
journalctl -u bmi-backend -f
journalctl -u nginx -f
```

## 🔧 Specific Update Scenarios

### Frontend-Only Changes

```bash
# Navigate to frontend directory
cd /path/to/your/bmichat/frontend

# Pull changes
git pull origin main

# Install dependencies
npm install

# Build for production
npm run build

# Restart frontend service
sudo systemctl restart bmi-frontend
```

### Backend-Only Changes

```bash
# Navigate to backend directory
cd /path/to/your/bmichat

# Pull changes
git pull origin main

# Update dependencies
pip install -r requirements.txt

# Restart backend service
sudo systemctl restart bmi-backend

# Check logs
tail -f logs/app.log
```

### Configuration Changes

```bash
# Update nginx configuration
sudo nano /etc/nginx/sites-available/bmi-chat

# Test and reload nginx
sudo nginx -t
sudo systemctl reload nginx

# Update environment variables
nano .env
sudo systemctl restart bmi-backend
```

### Database Changes

```bash
# Backup database
cp /path/to/your/bmichat/data/sqlite/bmi.db /path/to/your/bmichat/data/sqlite/bmi.db.backup.$(date +%Y%m%d_%H%M%S)

# Run migrations
python scripts/migrate_database.py

# Verify database integrity
python scripts/check_database.py
```

## 🚨 Rollback Procedure

If something goes wrong, follow these steps to rollback:

### Quick Rollback

```bash
# Stop services
sudo systemctl stop bmi-backend
sudo systemctl stop bmi-frontend

# Restore from backup
rm -rf /path/to/your/bmichat
cp -r /path/to/your/bmichat.backup.* /path/to/your/bmichat

# Restart services
sudo systemctl start bmi-backend
sudo systemctl start bmi-frontend
```

### Git Rollback

```bash
# Check git history
git log --oneline -10

# Rollback to previous commit
git reset --hard HEAD~1

# Force push if necessary (be careful!)
git push origin main --force
```

## 📊 Verification Checklist

After each update, verify:

- [ ] **Backend Health**: `curl -f https://bmi.engage-360.net/health`
- [ ] **Frontend Loading**: `curl -f https://bmi.engage-360.net`
- [ ] **Widget Functionality**: Test widget on demo page
- [ ] **Database Connectivity**: Check database connections
- [ ] **Log Files**: Monitor for errors in logs
- [ ] **Performance**: Check response times
- [ ] **SSL Certificate**: Verify HTTPS is working
- [ ] **CORS Headers**: Test widget from different origins

## 🔍 Troubleshooting

### Common Issues

1. **Service Won't Start**
   ```bash
   # Check service logs
   journalctl -u bmi-backend -n 50
   
   # Check for port conflicts
   netstat -tlnp | grep :3006
   ```

2. **Permission Issues**
   ```bash
   # Fix file permissions
   chown -R www-data:www-data /path/to/your/bmichat
   chmod -R 755 /path/to/your/bmichat
   ```

3. **Database Locked**
   ```bash
   # Check database file permissions
   ls -la /path/to/your/bmichat/data/sqlite/
   
   # Restart database service if needed
   sudo systemctl restart sqlite3
   ```

4. **Nginx Configuration Errors**
   ```bash
   # Test nginx configuration
   sudo nginx -t
   
   # Check nginx error logs
   sudo tail -f /var/log/nginx/error.log
   ```

## 📝 Post-Update Tasks

1. **Update Documentation**: Update any relevant documentation
2. **Notify Team**: Inform team members of the update
3. **Monitor Performance**: Watch for any performance issues
4. **Backup**: Create a new backup after successful update
5. **Test Widget**: Verify widget works on client websites

## 🎯 Best Practices

- **Always backup before updates**
- **Test changes in staging environment first**
- **Update during low-traffic periods**
- **Monitor logs during and after updates**
- **Have a rollback plan ready**
- **Document any configuration changes**
- **Verify all endpoints after updates**

## 📞 Emergency Contacts

- **Server Access**: root@147.93.44.169
- **Domain**: bmi.engage-360.net
- **Backup Location**: /path/to/your/bmichat.backup.*
- **Log Location**: /path/to/your/bmichat/logs/

---

**⚠️ Important**: Always test updates in a staging environment before applying to production. This guide assumes you have proper backups and rollback procedures in place.
