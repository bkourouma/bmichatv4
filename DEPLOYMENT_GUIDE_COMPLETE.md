# GUIDE DE DÉPLOIEMENT COMPLET - BMI CHAT

## ⚠️ ATTENTION CRITIQUE - MULTI-APPLICATIONS SUR LE SERVEUR

**Ce serveur VPS héberge plus de 5 applications utilisant Nginx. Toutes les commandes doivent être exécutées avec précaution pour ne PAS IMPACTER les autres sites.**

### Applications existantes détectées :
- engage-360.net
- agents.engage-360.net  
- chat.engage-360.net
- imhotepformation.engage-360.net
- bmi.engage-360.net (ancienne version)

---

## 📋 PRÉREQUIS

### Serveur VPS
- Ubuntu 22.04 LTS
- Accès root
- Docker et Docker Compose installés
- Nginx configuré pour plusieurs sites
- Certbot pour SSL

### Domaine
- `bmi.engage-360.net` pointant vers le serveur
- Certificat SSL Let's Encrypt

---

## 🗂️ STRUCTURE DES FICHIERS

### 1. DOCKER COMPOSE (docker-compose.yml)

```yaml
version: '3.8'
services:
  backend:
    build:
      context: .
      dockerfile: deployment/docker/Dockerfile.backend
    container_name: bmi-chat-backend
    ports:
      - "3006:3006"
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    environment:
      - ENVIRONMENT=production
    env_file:
      - .env
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3006/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  frontend:
    build:
      context: ./frontend
      dockerfile: ../deployment/docker/Dockerfile.frontend
    container_name: bmi-chat-frontend
    ports:
      - "8099:80"
    depends_on:
      - backend
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:80"]
      interval: 30s
      timeout: 10s
      retries: 3
```

### 2. DOCKERFILE BACKEND (deployment/docker/Dockerfile.backend)

```dockerfile
FROM python:3.11-slim

# Créer l'utilisateur non-root
RUN useradd --create-home --shell /bin/bash appuser

# Installer les dépendances système
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Définir le répertoire de travail
WORKDIR /app

# Copier les fichiers de dépendances
COPY deployment/docker/requirements.txt ./

# Installer les dépendances avec pip
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code source
COPY app/ ./app/
COPY deployment/ ./deployment/

# Créer les répertoires nécessaires
RUN mkdir -p /app/data /app/logs && \
    chown -R appuser:appuser /app

# Changer vers l'utilisateur non-root
USER appuser

# Exposer le port
EXPOSE 3006

# Commande de démarrage
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3006"]
```

### 3. DOCKERFILE FRONTEND (deployment/docker/Dockerfile.frontend)

```dockerfile
FROM node:18-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx/conf.d/default.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### 4. REQUIREMENTS.TXT (deployment/docker/requirements.txt)

```
fastapi
uvicorn[standard]
python-multipart
python-jose[cryptography]
passlib[bcrypt]
sqlalchemy
chromadb
openai
langchain
langchain-openai
langchain-community
langchain-chroma
sentence-transformers
pydantic
python-dotenv
aiofiles
jinja2
markdown
pypdf
python-docx
loguru
aiosqlite
```

### 5. NGINX CONFIGURATION FRONTEND (frontend/nginx/conf.d/default.conf)

```nginx
server {
    listen 80;
    server_name localhost;
    root /usr/share/nginx/html;
    index index.html;

    # React Router support
    location / {
        try_files $uri $uri/ /index.html;
    }

    # Static assets caching
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Widget static files
    location /widget/ {
        alias /usr/share/nginx/html/widget/;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

### 6. NGINX CONFIGURATION SERVEUR (/etc/nginx/sites-available/bmi-chat)

```nginx
# BMI Chat Configuration avec SSL
server {
    listen 80;
    server_name bmi.engage-360.net www.bmi.engage-360.net;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name bmi.engage-360.net www.bmi.engage-360.net;

    # Configuration SSL
    ssl_certificate /etc/letsencrypt/live/bmi.engage-360.net/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/bmi.engage-360.net/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;

    # Headers de sécurité
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # Frontend (React app)
    location / {
        proxy_pass http://localhost:8099;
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
        proxy_pass http://localhost:3006;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        # Headers CORS
        add_header Access-Control-Allow-Origin "https://bmi.engage-360.net" always;
        add_header Access-Control-Allow-Methods "GET, POST, PUT, DELETE, OPTIONS" always;
        add_header Access-Control-Allow-Headers "Content-Type, Authorization" always;
        add_header Access-Control-Allow-Credentials "true" always;

        # Gestion des requêtes preflight
        if ($request_method = 'OPTIONS') {
            add_header Access-Control-Allow-Origin "https://bmi.engage-360.net" always;
            add_header Access-Control-Allow-Methods "GET, POST, PUT, DELETE, OPTIONS" always;
            add_header Access-Control-Allow-Headers "Content-Type, Authorization" always;
            add_header Access-Control-Allow-Credentials "true" always;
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

    # Documentation API
    location /docs {
        proxy_pass http://localhost:3006/docs;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Widget statique
    location /widget/ {
        proxy_pass http://localhost:8099/widget/;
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

### 7. ENVIRONMENT FILE (.env)

```
# Environment Configuration
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# Base de données
DATABASE_URL=sqlite:///./data/bmi_chat.db

# API Keys
OPENAI_API_KEY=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

# Security
SECRET_KEY=7f3a9b2c5d8e1f4a6b9c3d2e5f8a1b4c7d9e2f5a8b1c4d7e9f2a5b8c1d4e7f9a

# Configuration CORS
CORS_ORIGINS=["https://bmi.engage-360.net","https://www.bmi.engage-360.net"]

# Configuration ChromaDB
CHROMA_PERSIST_DIRECTORY=/app/data/vectors
CHROMA_COLLECTION_NAME=bmi_documents

# Configuration des embeddings
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSION=1536

# Configuration du chat
CHAT_MODEL=gpt-4o
MAX_TOKENS=4000
TEMPERATURE=0.7

# Configuration de recherche
MIN_RELEVANCE_SCORE=0.3
MAX_CHUNKS_PER_QUERY=5
USE_RERANKING=true

# Configuration des logs
LOG_FILE=/app/logs/bmi_chat.log
LOG_FORMAT=json
```

### 8. FRONTEND ENVIRONMENT (frontend/.env.production)

```
VITE_API_URL=https://bmi.engage-360.net
VITE_WS_URL=wss://bmi.engage-360.net
```

---

## 🚀 WORKFLOW DE DÉPLOIEMENT

### ÉTAPE 1: PRÉPARATION DU SERVEUR

```bash
# Se connecter au serveur
ssh root@147.93.44.169

# Vérifier les applications existantes (IMPORTANT!)
docker ps -a
ls -la /etc/nginx/sites-enabled/
systemctl status nginx

# Créer le répertoire de travail
mkdir -p /opt/bmichat
cd /opt/bmichat
```

### ÉTAPE 2: CLONAGE DU REPOSITORY

```bash
# Cloner le repository
git clone https://github.com/bkourouma/bmichatv3.git .
```

### ÉTAPE 3: CONFIGURATION DES FICHIERS

```bash
# Créer le fichier .env
cat > .env << 'EOF'
# Environment Configuration
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# Base de données
DATABASE_URL=sqlite:///./data/bmi_chat.db

# API Keys
OPENAI_API_KEY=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

# Security
SECRET_KEY=7f3a9b2c5d8e1f4a6b9c3d2e5f8a1b4c7d9e2f5a8b1c4d7e9f2a5b8c1d4e7f9a

# Configuration CORS
CORS_ORIGINS=["https://bmi.engage-360.net","https://www.bmi.engage-360.net"]

# Configuration ChromaDB
CHROMA_PERSIST_DIRECTORY=/app/data/vectors
CHROMA_COLLECTION_NAME=bmi_documents

# Configuration des embeddings
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSION=1536

# Configuration du chat
CHAT_MODEL=gpt-4o
MAX_TOKENS=4000
TEMPERATURE=0.7

# Configuration de recherche
MIN_RELEVANCE_SCORE=0.3
MAX_CHUNKS_PER_QUERY=5
USE_RERANKING=true

# Configuration des logs
LOG_FILE=/app/logs/bmi_chat.log
LOG_FORMAT=json
EOF

# Créer l'environnement frontend
cd frontend
cat > .env.production << 'EOF'
VITE_API_URL=https://bmi.engage-360.net
VITE_WS_URL=wss://bmi.engage-360.net
EOF
cd ..
```

### ÉTAPE 4: CONFIGURATION NGINX (SÉCURISÉE)

```bash
# Sauvegarder la configuration existante
cp /etc/nginx/sites-available/bmi-chat /etc/nginx/sites-available/bmi-chat.backup 2>/dev/null || true

# Créer la nouvelle configuration
cat > /etc/nginx/sites-available/bmi-chat << 'EOF'
# BMI Chat Configuration avec SSL
server {
    listen 80;
    server_name bmi.engage-360.net www.bmi.engage-360.net;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name bmi.engage-360.net www.bmi.engage-360.net;

    # Configuration SSL
    ssl_certificate /etc/letsencrypt/live/bmi.engage-360.net/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/bmi.engage-360.net/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;

    # Headers de sécurité
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # Frontend (React app)
    location / {
        proxy_pass http://localhost:8099;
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
        proxy_pass http://localhost:3006;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        # Headers CORS
        add_header Access-Control-Allow-Origin "https://bmi.engage-360.net" always;
        add_header Access-Control-Allow-Methods "GET, POST, PUT, DELETE, OPTIONS" always;
        add_header Access-Control-Allow-Headers "Content-Type, Authorization" always;
        add_header Access-Control-Allow-Credentials "true" always;

        # Gestion des requêtes preflight
        if ($request_method = 'OPTIONS') {
            add_header Access-Control-Allow-Origin "https://bmi.engage-360.net" always;
            add_header Access-Control-Allow-Methods "GET, POST, PUT, DELETE, OPTIONS" always;
            add_header Access-Control-Allow-Headers "Content-Type, Authorization" always;
            add_header Access-Control-Allow-Credentials "true" always;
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

    # Documentation API
    location /docs {
        proxy_pass http://localhost:3006/docs;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Widget statique
    location /widget/ {
        proxy_pass http://localhost:8099/widget/;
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

# Activer le site
ln -sf /etc/nginx/sites-available/bmi-chat /etc/nginx/sites-enabled/

# Tester la configuration Nginx
nginx -t

# Si OK, recharger Nginx
systemctl reload nginx
```

### ÉTAPE 5: DÉPLOIEMENT DOCKER

```bash
# Construire et démarrer les containers
docker-compose build
docker-compose up -d

# Vérifier le statut
docker-compose ps
docker-compose logs backend
docker-compose logs frontend
```

### ÉTAPE 6: TESTS DE VALIDATION

```bash
# Test du backend
curl http://localhost:3006/health

# Test du frontend
curl http://localhost:8099

# Test SSL
curl -I https://bmi.engage-360.net

# Test de l'API
curl -X POST http://localhost:3006/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "test", "session_id": "test-123"}'
```

---

## 🔧 PROBLÈMES RENCONTRÉS ET SOLUTIONS

### 1. **GitHub Push Protection**
**Problème:** `remote: error: GH013: Repository rule violations found for refs/heads/main. - Push cannot contain secrets`
**Solution:** Création d'un nouveau repository `bmichatv3` pour éviter l'historique avec secrets

### 2. **Docker Installation Conflicts**
**Problème:** `containerd.io : Conflicts: containerd` et `E: Unable to locate package wget`
**Solution:** 
```bash
# Supprimer les packages conflictuels
apt remove docker docker.io containerd runc
# Réinstaller Docker proprement
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
```

### 3. **Docker Daemon Not Running**
**Problème:** `Cannot connect to the Docker daemon at unix:///var/run/docker.sock`
**Solution:**
```bash
systemctl start docker
systemctl enable docker
```

### 4. **Nginx Configuration Conflicts**
**Problème:** `conflicting server name "bmi.engage-360.net" on 0.0.0.0:80, ignored`
**Solution:** Vérification et nettoyage des configurations existantes avant déploiement

### 5. **Python Dependencies Issues**
**Problème:** `ModuleNotFoundError: No module named 'aiosqlite'`
**Solution:** Passage de Poetry vers pip avec `requirements.txt` sans contraintes de version

### 6. **Frontend API Configuration**
**Problème:** Frontend tentant de se connecter à `localhost:3006` au lieu de `https://bmi.engage-360.net`
**Solution:** Création de `frontend/.env.production` avec `VITE_API_URL=https://bmi.engage-360.net`

### 7. **Missing Environment Variables**
**Problème:** `pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings | secret_key | Field required`
**Solution:** Vérification et correction du fichier `.env` avec toutes les variables requises

### 8. **Docker Build Context Issues**
**Problème:** `target frontend: failed to solve: failed to compute cache key: ... "/deployment/docker/nginx/conf.d/default.conf": not found`
**Solution:** Correction des chemins dans les Dockerfiles et création des fichiers manquants

---

## 🛡️ COMMANDES DE SÉCURITÉ POUR MULTI-APPLICATIONS

### Vérification avant modification
```bash
# Lister tous les containers
docker ps -a

# Lister tous les sites Nginx
ls -la /etc/nginx/sites-enabled/

# Vérifier les ports utilisés
netstat -tlnp | grep :80
netstat -tlnp | grep :443
netstat -tlnp | grep :3006
netstat -tlnp | grep :8099
```

### Sauvegarde avant modification
```bash
# Sauvegarder la configuration Nginx
cp /etc/nginx/sites-available/bmi-chat /etc/nginx/sites-available/bmi-chat.backup

# Sauvegarder les containers existants
docker-compose down
docker save bmichat-backend > bmichat-backend-backup.tar
docker save bmichat-frontend > bmichat-frontend-backup.tar
```

### Restauration en cas de problème
```bash
# Restaurer la configuration Nginx
cp /etc/nginx/sites-available/bmi-chat.backup /etc/nginx/sites-available/bmi-chat
systemctl reload nginx

# Restaurer les containers
docker load < bmichat-backend-backup.tar
docker load < bmichat-frontend-backup.tar
docker-compose up -d
```

---

## 📊 MONITORING ET MAINTENANCE

### Commandes de monitoring
```bash
# Statut des containers
docker-compose ps

# Logs en temps réel
docker-compose logs -f

# Utilisation des ressources
docker stats

# Health checks
curl https://bmi.engage-360.net/health
```

### Maintenance
```bash
# Mise à jour des containers
docker-compose pull
docker-compose up -d

# Nettoyage des images non utilisées
docker image prune -f

# Renouvellement SSL
certbot renew
systemctl reload nginx
```

---

## ✅ VALIDATION FINALE

Après déploiement, vérifier :

1. **Application accessible:** `https://bmi.engage-360.net`
2. **API fonctionnelle:** `https://bmi.engage-360.net/api/`
3. **Health check:** `https://bmi.engage-360.net/health`
4. **SSL valide:** Certificat vert dans le navigateur
5. **Autres sites intacts:** Vérifier que les autres applications fonctionnent toujours

**🎉 Déploiement réussi ! L'application BMI Chat est maintenant opérationnelle en production.** 