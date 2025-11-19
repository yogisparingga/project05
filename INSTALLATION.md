# Installation Guide - Server Monitoring Application

Panduan instalasi lengkap untuk aplikasi monitoring server.

## Daftar Isi

1. [Persyaratan Sistem](#persyaratan-sistem)
2. [Instalasi API Server](#instalasi-api-server)
3. [Instalasi Monitoring Agent](#instalasi-monitoring-agent)
4. [Konfigurasi](#konfigurasi)
5. [Troubleshooting](#troubleshooting)

## Persyaratan Sistem

### API Server (Central Server)
- OS: Linux/Windows/macOS
- Node.js: 16.x atau lebih tinggi
- MongoDB: 4.x atau lebih tinggi
- RAM: Minimal 2GB
- Disk: Minimal 10GB

### Monitoring Agent (Servers yang akan dimonitor)
- OS: Linux (Ubuntu, Debian, CentOS, RHEL)
- Python: 3.8 atau lebih tinggi
- Root/sudo access
- Network: Koneksi ke API server

## Instalasi API Server

### 1. Install Dependencies

#### MongoDB
```bash
# Ubuntu/Debian
sudo apt-get install -y mongodb-org

# CentOS/RHEL
sudo yum install -y mongodb-org

# Start MongoDB
sudo systemctl start mongod
sudo systemctl enable mongod
```

#### Node.js
```bash
# Ubuntu/Debian
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# CentOS/RHEL
curl -fsSL https://rpm.nodesource.com/setup_18.x | sudo bash -
sudo yum install -y nodejs
```

### 2. Setup API Server

```bash
cd api-server

# Install dependencies
npm install

# Copy environment file
cp .env.example .env

# Edit configuration
nano .env
```

### 3. Configure Environment

Edit file `.env`:

```env
PORT=3000
NODE_ENV=production
MONGODB_URI=mongodb://localhost:27017/monitoring
API_KEY=ganti-dengan-api-key-yang-aman
JWT_SECRET=ganti-dengan-jwt-secret-yang-aman
CORS_ORIGIN=*
```

### 4. Start API Server

```bash
# Development mode
npm run dev

# Production mode
npm start
```

### 5. Setup sebagai Service (Optional)

Buat file `/etc/systemd/system/monitoring-api.service`:

```ini
[Unit]
Description=Monitoring API Server
After=network.target mongod.service

[Service]
Type=simple
User=root
WorkingDirectory=/path/to/api-server
Environment="NODE_ENV=production"
ExecStart=/usr/bin/node /path/to/api-server/src/index.js
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable dan start service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable monitoring-api
sudo systemctl start monitoring-api
sudo systemctl status monitoring-api
```

### 6. Verifikasi

Akses browser:
- Health check: http://your-server:3000/health
- Dashboard: http://your-server:3000/

## Instalasi Monitoring Agent

### 1. Install di Server Target

```bash
# Clone atau copy monitoring-agent directory ke server
cd monitoring-agent

# Install dependencies
pip3 install -r requirements.txt

# Atau menggunakan virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Konfigurasi Agent

Edit file `config/config.yaml`:

```yaml
api_server:
  url: "http://your-api-server:3000"
  api_key: "sama-dengan-api-key-di-server"

# Aktifkan/nonaktifkan monitoring sesuai kebutuhan
mysql:
  enabled: true
  host: "localhost"
  user: "monitoring_user"
  password: "password"

file_monitoring:
  enabled: true
  paths:
    - "/home/*/public_html"

webserver:
  enabled: true
  type: "auto"  # auto-detect apache/nginx

security:
  enabled: true
```

### 3. Setup MySQL Monitoring (Optional)

Jika ingin monitoring MySQL:

```sql
CREATE USER 'monitoring_user'@'localhost' IDENTIFIED BY 'password';
GRANT PROCESS, REPLICATION CLIENT, SELECT ON *.* TO 'monitoring_user'@'localhost';
FLUSH PRIVILEGES;
```

### 4. Setup Apache/Nginx Status (Optional)

**Apache:**
```bash
sudo a2enmod status

# Tambahkan ke config Apache
<Location /server-status>
    SetHandler server-status
    Require local
</Location>

sudo systemctl restart apache2
```

**Nginx:**
```nginx
# Tambahkan ke config Nginx
location /nginx_status {
    stub_status on;
    access_log off;
    allow 127.0.0.1;
    deny all;
}

sudo systemctl restart nginx
```

### 5. Install Agent

Gunakan script installer:

```bash
sudo python3 install.py --server-url http://your-api-server:3000 --api-key your-api-key --enable
```

Atau manual:

```bash
# Copy files
sudo cp agent.py /usr/local/bin/monitoring-agent
sudo chmod +x /usr/local/bin/monitoring-agent
sudo cp -r monitors /usr/local/lib/monitoring-agent/
sudo cp config/config.yaml /etc/monitoring-agent/config.yaml

# Create systemd service
sudo cp monitoring-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable monitoring-agent
sudo systemctl start monitoring-agent
```

### 6. Verifikasi Agent

```bash
# Check status
sudo systemctl status monitoring-agent

# View logs
sudo journalctl -u monitoring-agent -f

# Test mode
python3 agent.py --test --config config/config.yaml
```

## Konfigurasi Lanjutan

### Firewall

Buka port yang diperlukan:

```bash
# API Server
sudo ufw allow 3000/tcp

# MongoDB (jika external)
sudo ufw allow 27017/tcp
```

### Nginx Reverse Proxy (Recommended)

```nginx
server {
    listen 80;
    server_name monitoring.yourdomain.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```

### SSL dengan Let's Encrypt

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d monitoring.yourdomain.com
```

## Monitoring Multiple Servers

Ulangi [Instalasi Monitoring Agent](#instalasi-monitoring-agent) di setiap server yang ingin dimonitor. Semua agent akan mengirim data ke API server yang sama.

## Troubleshooting

### Agent tidak bisa connect ke API Server

1. Check koneksi network
```bash
curl http://your-api-server:3000/health
```

2. Check firewall
```bash
sudo ufw status
```

3. Check API key di config agent

### MongoDB connection error

```bash
# Check MongoDB status
sudo systemctl status mongod

# Check MongoDB logs
sudo tail -f /var/log/mongodb/mongod.log
```

### Permission denied errors

Pastikan agent berjalan sebagai root atau user dengan permission yang cukup:

```bash
sudo systemctl restart monitoring-agent
```

### Data tidak muncul di dashboard

1. Check agent logs
```bash
sudo journalctl -u monitoring-agent -f
```

2. Check API server logs
```bash
sudo journalctl -u monitoring-api -f
```

3. Check MongoDB data
```bash
mongo
use monitoring
db.metrics.find().limit(5)
```

## Maintenance

### Backup Database

```bash
mongodump --db monitoring --out /backup/monitoring-$(date +%Y%m%d)
```

### Cleanup Old Metrics

Metrics otomatis dihapus setelah 30 hari. Untuk manual cleanup:

```bash
curl -X DELETE http://your-api-server:3000/api/metrics/cleanup?days=30
```

### Update Agent

```bash
cd monitoring-agent
git pull  # atau copy files baru
sudo systemctl restart monitoring-agent
```

### Update API Server

```bash
cd api-server
npm install
sudo systemctl restart monitoring-api
```

## Support

Untuk bantuan lebih lanjut, silakan buat issue di repository atau hubungi administrator sistem.
