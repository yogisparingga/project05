# Server Monitoring Application

Aplikasi monitoring server yang komprehensif untuk Linux servers.

## Fitur

- **System Monitoring**
  - CPU usage dan load average
  - RAM dan Swap memory
  - Disk usage dan I/O
  - Network traffic dan koneksi

- **Security Monitoring**
  - Log akses login root
  - Failed login attempts
  - SSH access monitoring

- **File System Monitoring**
  - Perubahan file di /home/*/public_html
  - File integrity monitoring

- **Database Monitoring**
  - MySQL connection monitoring
  - Slow query analysis
  - Query performance metrics
  - Database size dan table stats

- **Web Server Monitoring**
  - Apache/Nginx load dan status
  - Active connections
  - Request rate dan response time
  - Error log monitoring

## Struktur Proyek

```
.
├── monitoring-agent/     # Python agent untuk diinstall di server
├── api-server/          # API server pusat (Node.js)
├── dashboard/           # Web dashboard (React)
└── docs/               # Dokumentasi
```

## Quick Start

### 1. Setup API Server

```bash
cd api-server
npm install
npm start
```

### 2. Install Monitoring Agent di Server

```bash
cd monitoring-agent
pip install -r requirements.txt
sudo python install.py --server-url http://your-api-server:3000
```

### 3. Akses Dashboard

Buka browser: `http://your-api-server:3000/dashboard`

## Requirements

- **Monitoring Agent**: Python 3.8+, Linux OS
- **API Server**: Node.js 16+, MongoDB/PostgreSQL
- **Dashboard**: Modern browser (Chrome, Firefox, Safari)

## License

MIT
