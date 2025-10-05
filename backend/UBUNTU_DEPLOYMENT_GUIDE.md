# Ubuntu Server Deployment Guide (Without Docker)

This guide provides step-by-step instructions for deploying your Django AI Teacher project on an Ubuntu server without using Docker.

## Prerequisites

- Ubuntu 20.04 LTS or 22.04 LTS server
- Root or sudo access
- Domain name (optional, for SSL)
- Basic knowledge of Linux commands

## 1. System Update and Basic Setup

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install essential packages
sudo apt install -y python3 python3-pip python3-venv nginx postgresql postgresql-contrib redis-server git curl wget htop
```

## 2. Create System User and Directories

```bash
# Create dedicated user for the application
sudo useradd -m -s /bin/bash -G www-data ailearn

# Create necessary directories
sudo mkdir -p /var/www/ailearn
sudo mkdir -p /var/www/ailearn/static
sudo mkdir -p /var/www/ailearn/media
sudo mkdir -p /var/www/ailearn/voices
sudo mkdir -p /var/log/ailearn

# Set proper ownership
sudo chown -R ailearn:www-data /var/www/ailearn
sudo chown -R ailearn:www-data /var/log/ailearn
sudo chmod -R 755 /var/www/ailearn
```

## 3. Install Python Dependencies

```bash
# Switch to application user
sudo su - ailearn

# Navigate to application directory
cd /var/www/ailearn

# Create Python virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install Python packages
pip install -r requirements.txt

# Install additional packages for production
pip install gunicorn psycopg2-binary python-decouple
```

## 4. Database Setup (PostgreSQL)

```bash
# Switch back to root
exit

# Create database and user
sudo -u postgres psql

# In PostgreSQL shell:
CREATE DATABASE ailearn_db;
CREATE USER ailearn_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE ailearn_db TO ailearn_user;
ALTER USER ailearn_user CREATEDB;
\q
```

## 5. Configure Environment Variables

```bash
# Edit as ailearn user
sudo su - ailearn
cd /var/www/ailearn

# Create .env file
cat > .env << EOF
DEBUG=False
SECRET_KEY='your-secret-key-here'
DATABASE_URL=postgresql://ailearn_user:your_secure_password@localhost:5432/ailearn_db
ALLOWED_HOSTS=your-domain.com,www.your-domain.com,localhost,127.0.0.1
STATIC_URL=/static/
STATIC_ROOT=/var/www/ailearn/static
MEDIA_URL=/media/
MEDIA_ROOT=/var/www/ailearn/media
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_BROWSER_XSS_FILTER=True
SECURE_CONTENT_TYPE_NOSNIFF=True
X_FRAME_OPTIONS=DENY
EOF
```

## 6. Run Database Migrations

```bash
# Activate virtual environment and run migrations
source venv/bin/activate
cd /var/www/ailearn

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Create superuser (optional)
# python manage.py createsuperuser
```

## 7. Configure Gunicorn

```bash
# Create Gunicorn configuration
cat > gunicorn.conf.py << EOF
import multiprocessing

bind = "127.0.0.1:8000"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 2
max_requests = 1000
max_requests_jitter = 50
log_level = "info"
accesslog = "/var/log/ailearn/access.log"
errorlog = "/var/log/ailearn/error.log"
capture_output = True
pidfile = "/var/run/ailearn.pid"
user = "ailearn"
group = "www-data"
raw_env = [
    "DJANGO_SETTINGS_MODULE=config.settings",
]
EOF
```

## 8. Create Systemd Service

```bash
# Create systemd service file
sudo cat > /etc/systemd/system/ailearn.service << EOF
[Unit]
Description=Django AI Teacher Application
After=network.target postgresql.service redis-server.service

[Service]
Type=simple
User=ailearn
Group=www-data
WorkingDirectory=/var/www/ailearn
Environment="PATH=/var/www/ailearn/venv/bin"
ExecStart=/var/www/ailearn/venv/bin/gunicorn --config gunicorn.conf.py --chdir /var/www/ailearn config.wsgi:application
ExecReload=/bin/kill -s HUP $MAINPID
ExecStop=/bin/kill -s TERM $MAINPID
Restart=always
RestartSec=10
SyslogIdentifier=ailearn

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/www/ailearn /var/log/ailearn
CapabilityBoundingSet=~CAP_SYS_ADMIN ~CAP_NET_ADMIN

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd and start service
sudo systemctl daemon-reload
sudo systemctl enable ailearn
sudo systemctl start ailearn
sudo systemctl status ailearn
```

## 9. Configure Nginx

```bash
# Remove default nginx site
sudo rm /etc/nginx/sites-available/default
sudo rm /etc/nginx/sites-enabled/default

# Create nginx configuration
sudo cat > /etc/nginx/sites-available/ailearn << EOF
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline'" always;

    # Logs
    access_log /var/log/nginx/ailearn_access.log;
    error_log /var/log/nginx/ailearn_error.log;

    # Static files
    location /static/ {
        alias /var/www/ailearn/static/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # Media files
    location /media/ {
        alias /var/www/ailearn/media/;
        expires 7d;
        add_header Cache-Control "public";
    }

    # Main application
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;

        # Buffer settings
        proxy_buffering on;
        proxy_buffer_size 128k;
        proxy_buffers 4 256k;
        proxy_busy_buffers_size 256k;
    }

    # Deny access to sensitive files
    location ~ /\. {
        deny all;
        access_log off;
        log_not_found off;
    }

    # Health check endpoint
    location /health/ {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }
}
EOF

# Enable site and restart nginx
sudo ln -s /etc/nginx/sites-available/ailearn /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
sudo systemctl restart nginx
```

## 10. SSL Certificate (Let's Encrypt)

```bash
# Install Certbot
sudo apt install -y certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot --nginx -d your-domain.com -d www.your-domain.com

# Auto-renewal (add to crontab)
sudo crontab -e
# Add this line:
# 0 12 * * * /usr/bin/certbot renew --quiet
```

## 11. Redis Configuration (Optional)

```bash
# Configure Redis for caching
sudo cat > /etc/redis/redis.conf << EOF
# ... existing configuration ...

# Bind to localhost only
bind 127.0.0.1 ::1

# Protected mode
protected-mode yes

# Require password (optional)
# requirepass your_redis_password

# Max memory policy
maxmemory 256mb
maxmemory-policy allkeys-lru
EOF

sudo systemctl restart redis-server
```

## 12. Backup Configuration

```bash
# Create backup script
sudo cat > /usr/local/bin/backup_ailearn.sh << 'EOF'
#!/bin/bash

BACKUP_DIR="/var/backups/ailearn"
DATE=$(date +%Y%m%d_%H%M%S)

# Create backup directory
mkdir -p $BACKUP_DIR

# Backup database
sudo -u postgres pg_dump ailearn_db > $BACKUP_DIR/db_backup_$DATE.sql

# Backup uploaded files
tar -czf $BACKUP_DIR/media_backup_$DATE.tar.gz /var/www/ailearn/media/

# Backup configuration
tar -czf $BACKUP_DIR/config_backup_$DATE.tar.gz /var/www/ailearn/.env

# Keep only last 7 days of backups
find $BACKUP_DIR -type f -name "*.sql" -mtime +7 -delete
find $BACKUP_DIR -type f -name "*.tar.gz" -mtime +7 -delete

echo "Backup completed: $DATE"
EOF

# Make script executable
sudo chmod +x /usr/local/bin/backup_ailearn.sh

# Add to crontab for daily backups
sudo crontab -e
# Add this line:
# 0 2 * * * /usr/local/bin/backup_ailearn.sh
```

## 13. Monitoring and Maintenance

```bash
# Install monitoring tools
sudo apt install -y htop iotop nethogs

# Create log rotation
sudo cat > /etc/logrotate.d/ailearn << EOF
/var/log/ailearn/*.log {
    daily
    missingok
    rotate 52
    compress
    delaycompress
    notifempty
    create 644 ailearn www-data
}

/var/log/nginx/*ailearn*.log {
    daily
    missingok
    rotate 52
    compress
    delaycompress
    notifempty
    create 644 www-data www-data
    postrotate
        systemctl reload nginx
    endscript
}
EOF
```

## 14. Security Hardening

```bash
# Configure firewall
sudo ufw --force reset
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 'Nginx Full'
sudo ufw --force enable

# Install fail2ban
sudo apt install -y fail2ban

# Configure fail2ban for nginx
sudo cat > /etc/fail2ban/jail.local << EOF
[nginx-http-auth]
enabled = true
port = http,https
filter = nginx-http-auth
logpath = /var/log/nginx/error.log
maxretry = 3
bantime = 3600

[nginx-noscript]
enabled = true
port = http,https
filter = nginx-noscript
logpath = /var/log/nginx/access.log
maxretry = 6
bantime = 3600

[nginx-badbots]
enabled = true
port = http,https
filter = nginx-badbots
logpath = /var/log/nginx/access.log
maxretry = 2
bantime = 3600
EOF

sudo systemctl restart fail2ban
```

## 15. Deployment Script

```bash
# Create deployment script
sudo cat > /usr/local/bin/deploy_ailearn.sh << 'EOF'
#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting deployment...${NC}"

# Navigate to project directory
cd /var/www/ailearn

# Activate virtual environment
source venv/bin/activate

# Pull latest changes (if using git)
if [ -d .git ]; then
    echo -e "${YELLOW}Pulling latest changes...${NC}"
    git pull origin main
fi

# Install/update requirements
echo -e "${YELLOW}Installing requirements...${NC}"
pip install -r requirements.txt

# Run migrations
echo -e "${YELLOW}Running migrations...${NC}"
python manage.py migrate

# Collect static files
echo -e "${YELLOW}Collecting static files...${NC}"
python manage.py collectstatic --noinput

# Restart services
echo -e "${YELLOW}Restarting services...${NC}"
sudo systemctl restart ailearn
sudo systemctl reload nginx

# Check service status
if systemctl is-active --quiet ailearn; then
    echo -e "${GREEN}Deployment successful!${NC}"
    echo -e "${GREEN}Application is running on: http://your-domain.com${NC}"
else
    echo -e "${RED}Deployment failed! Check logs.${NC}"
    exit 1
fi
EOF

# Make script executable
sudo chmod +x /usr/local/bin/deploy_ailearn.sh
```

## 16. Troubleshooting Commands

```bash
# Check service status
sudo systemctl status ailearn
sudo systemctl status nginx
sudo systemctl status postgresql
sudo systemctl status redis-server

# View logs
sudo tail -f /var/log/ailearn/error.log
sudo tail -f /var/log/nginx/ailearn_error.log
sudo tail -f /var/log/ailearn/access.log

# Restart services
sudo systemctl restart ailearn
sudo systemctl reload nginx

# Check database connection
sudo -u postgres psql -h localhost -d ailearn_db -c "SELECT 1;"

# Test application
curl -I http://localhost/health/
```

## 17. Performance Optimization

```bash
# Install and configure Redis for caching
sudo apt install -y redis-server

# Configure Django caching in settings.py
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}

# Install and configure PostgreSQL for better performance
sudo apt install -y postgresql-contrib

# Create indexes for better query performance
python manage.py sqlmigrate
```

## 18. File Permissions and Security

```bash
# Set proper file permissions
sudo chown -R ailearn:www-data /var/www/ailearn
sudo find /var/www/ailearn -type f -name "*.py" -exec chmod 644 {} \;
sudo find /var/www/ailearn -type d -exec chmod 755 {} \;
sudo chmod -R 775 /var/www/ailearn/media
sudo chmod -R 775 /var/www/ailearn/voices
sudo chmod 600 /var/www/ailearn/.env

# Set proper log permissions
sudo chown -R ailearn:www-data /var/log/ailearn
sudo chmod -R 755 /var/log/ailearn
```

## 19. SSL and Security Headers

```bash
# Update Nginx configuration for SSL
sudo cat > /etc/nginx/sites-available/ailearn << EOF
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com www.your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    # SSL Security
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-SHA256:ECDHE-RSA-AES256-SHA384;
    ssl_prefer_server_ciphers off;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # ... rest of configuration same as before ...
}
EOF

sudo nginx -t
sudo systemctl reload nginx
```

## 20. Final Steps

1. **Test the deployment:**
   ```bash
   curl -I https://your-domain.com/health/
   ```

2. **Monitor logs:**
   ```bash
   sudo tail -f /var/log/ailearn/error.log
   sudo tail -f /var/log/nginx/ailearn_access.log
   ```

3. **Set up monitoring:**
   - Configure log aggregation
   - Set up alerts for service failures
   - Monitor resource usage

4. **Regular maintenance:**
   - Update system packages regularly
   - Monitor disk space usage
   - Review and rotate logs
   - Test backup restoration

## Support

If you encounter issues:

1. Check service status: `sudo systemctl status ailearn`
2. Review logs: `sudo tail -f /var/log/ailearn/error.log`
3. Test database connection
4. Verify file permissions
5. Check Nginx configuration: `sudo nginx -t`

## Cost Estimation

- **Server**: $5-20/month (DigitalOcean, Linode, Vultr)
- **Domain**: $10-15/year
- **SSL Certificate**: Free (Let's Encrypt)
- **Total**: $70-250/year depending on server size

This deployment method provides full control over the server environment and is suitable for production use.
