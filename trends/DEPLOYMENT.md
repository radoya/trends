# Deployment Guide

This guide covers deploying the PyTrends API to your production server at `https://trends.syntax.media/trends`.

## Prerequisites

- Linux server (Ubuntu/Debian recommended)
- Python 3.8+
- Nginx
- SSL certificate for your domain
- Git installed

## Deployment Steps

### 1. Clone Repository on Server

```bash
# Navigate to your deployment directory
cd /opt

# Clone from GitHub
sudo git clone https://github.com/radoya/trends.git
cd trends

# Set proper ownership (adjust user as needed)
sudo chown -R www-data:www-data /opt/trends
```

### 2. Setup Python Environment

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r trends/requirements.txt
```

### 3. Configure Environment Variables

```bash
# Copy example environment file
cp trends/env.example trends/.env

# Edit environment variables
nano trends/.env
```

Update the following in `.env`:
- `HOST=127.0.0.1` (bind to localhost only, nginx will proxy)
- `PORT=8000`
- `API_KEY=your-secure-api-key-here` (generate a strong key)
- `ALLOWED_ORIGINS=https://trends.syntax.media` (your domain)

### 4. Install and Start Systemd Service

```bash
# Copy service file
sudo cp trends/deployment/trends-api.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable trends-api

# Start service
sudo systemctl start trends-api

# Check status
sudo systemctl status trends-api
```

### 5. Configure Nginx

```bash
# Copy nginx configuration
sudo cp trends/deployment/nginx.conf /etc/nginx/sites-available/trends-api

# Update SSL certificate paths in the config
sudo nano /etc/nginx/sites-available/trends-api
# Edit these lines:
#   ssl_certificate /path/to/your/certificate.crt
#   ssl_certificate_key /path/to/your/private.key

# Enable site
sudo ln -s /etc/nginx/sites-available/trends-api /etc/nginx/sites-enabled/

# Test configuration
sudo nginx -t

# Reload nginx
sudo systemctl reload nginx
```

### 6. Test Deployment

```bash
# Test health endpoint
curl https://trends.syntax.media/trends/health

# Test API endpoint
curl -X POST https://trends.syntax.media/trends/api/trends \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"keyword": "Python", "geo": "US"}'
```

## Service Management

### View Logs

```bash
# Follow logs in real-time
sudo journalctl -u trends-api -f

# View last 100 lines
sudo journalctl -u trends-api -n 100

# View logs from today
sudo journalctl -u trends-api --since today
```

### Service Control

```bash
# Start service
sudo systemctl start trends-api

# Stop service
sudo systemctl stop trends-api

# Restart service
sudo systemctl restart trends-api

# Check status
sudo systemctl status trends-api

# Disable service
sudo systemctl disable trends-api
```

### Update Application

```bash
# Navigate to project directory
cd /opt/trends

# Pull latest changes
sudo git pull origin main

# Activate virtual environment and update dependencies
source venv/bin/activate
pip install -r trends/requirements.txt

# Restart service
sudo systemctl restart trends-api

# Check status
sudo systemctl status trends-api
```

## n8n Integration

Configure your n8n HTTP Request node:

**Endpoint**: `https://trends.syntax.media/trends/api/trends`

**Method**: `POST`

**Headers**:
```json
{
  "Content-Type": "application/json",
  "X-API-Key": "your-api-key"
}
```

**Body**:
```json
{
  "keyword": "{{ $json.topic }}",
  "timeframe": "now 7-d",
  "geo": "US"
}
```

## Troubleshooting

### Service Won't Start

```bash
# Check logs for errors
sudo journalctl -u trends-api -n 50

# Verify Python environment
cd /opt/trends
source venv/bin/activate
python -c "from trends import app; print('OK')"

# Check file permissions
ls -la /opt/trends
```

### 502 Bad Gateway (Nginx Error)

```bash
# Check if service is running
sudo systemctl status trends-api

# Check nginx error logs
sudo tail -f /var/log/nginx/error.log

# Verify port 8000 is listening
sudo netstat -tlnp | grep 8000
```

### API Returns Errors

```bash
# Check application logs
sudo journalctl -u trends-api -f

# Test locally on server
curl http://127.0.0.1:8000/health

# Verify environment variables
sudo cat /opt/trends/trends/.env
```

### SSL Certificate Issues

```bash
# Verify certificate paths in nginx config
sudo nano /etc/nginx/sites-available/trends-api

# Test certificate
sudo openssl x509 -in /path/to/certificate.crt -text -noout

# Check nginx configuration
sudo nginx -t
```

## Security Recommendations

1. **Use strong API key**: Generate with `openssl rand -hex 32`
2. **Firewall rules**: Only allow HTTPS (443) and SSH (22)
3. **Regular updates**: Keep system and dependencies updated
4. **Monitor logs**: Set up log rotation and monitoring
5. **Rate limiting**: Consider adding rate limiting in nginx for production

## Performance Tuning

### Increase Workers

Edit `trends/deployment/trends-api.service`:
```ini
ExecStart=/opt/trends/venv/bin/uvicorn app:app --host 127.0.0.1 --port 8000 --workers 4
```

### Enable Nginx Caching (Optional)

Add to nginx config location block:
```nginx
proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=trends_cache:10m max_size=100m;
proxy_cache trends_cache;
proxy_cache_valid 200 5m;
```

## Backup

```bash
# Backup configuration
sudo tar -czf trends-backup-$(date +%Y%m%d).tar.gz /opt/trends/trends/.env

# Restore
sudo tar -xzf trends-backup-YYYYMMDD.tar.gz -C /
```

