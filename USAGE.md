# Panduan Penggunaan - Server Monitoring Application

Panduan lengkap penggunaan aplikasi monitoring server.

## Daftar Isi

1. [Dashboard](#dashboard)
2. [Monitoring Features](#monitoring-features)
3. [API Usage](#api-usage)
4. [Alerts](#alerts)
5. [Best Practices](#best-practices)

## Dashboard

### Akses Dashboard

Buka browser dan akses:
```
http://your-server:3000/
```

### Tampilan Utama

Dashboard menampilkan:
- **Total Servers**: Jumlah total server yang terdaftar
- **Online Servers**: Server yang aktif mengirim data
- **Offline Servers**: Server yang tidak aktif (>5 menit tidak ada data)

### Server List

Klik pada card server untuk melihat detail monitoring. Setiap card menampilkan:
- Hostname
- Status (Online/Offline)
- Platform
- Last seen timestamp

## Monitoring Features

### 1. System Monitoring

**CPU Monitoring:**
- CPU usage per core
- Total CPU usage
- Load average (1m, 5m, 15m)
- CPU frequency

**Memory Monitoring:**
- RAM usage (total, used, available, free)
- RAM percentage
- Swap memory usage
- Cache dan buffers

**Disk Monitoring:**
- Disk usage per partition
- Total, used, free space
- Disk I/O statistics
- Read/write operations

**Cara Melihat:**
1. Pilih server dari list
2. Tab "Overview" atau "System"
3. Lihat grafik dan statistik real-time

### 2. Network Monitoring

**Traffic Monitoring:**
- Bytes sent/received
- Packets sent/received
- Per-interface statistics
- Error dan drop counts

**Connection Monitoring:**
- Active connections
- Connection states (ESTABLISHED, LISTEN, dll)
- Top processes dengan koneksi
- Port yang digunakan

**Cara Melihat:**
1. Pilih server
2. Tab "Network"
3. Monitor traffic dan connections

### 3. MySQL Monitoring

**Database Performance:**
- Active connections
- Queries per second
- Slow query count
- Thread statistics

**Query Analysis:**
- Slow query log
- Query execution time
- Rows examined
- Most expensive queries

**Database Size:**
- Database sizes
- Table counts
- Index sizes

**Cara Setup:**
```sql
-- Buat user monitoring
CREATE USER 'monitoring_user'@'localhost' IDENTIFIED BY 'password';
GRANT PROCESS, REPLICATION CLIENT, SELECT ON *.* TO 'monitoring_user'@'localhost';
FLUSH PRIVILEGES;
```

**Cara Melihat:**
1. Pilih server
2. Tab "MySQL"
3. Monitor status dan slow queries

### 4. File Change Monitoring

**Monitored Directories:**
- `/home/*/public_html` (default)
- Custom paths sesuai konfigurasi

**Tracked Events:**
- File created
- File modified
- File deleted
- File moved

**File Information:**
- File size
- Modification time
- MD5 hash
- Change type

**Cara Konfigurasi:**
```yaml
# config/config.yaml
file_monitoring:
  enabled: true
  paths:
    - "/home/*/public_html"
    - "/var/www/html"
  exclude_patterns:
    - "*.log"
    - "*.tmp"
    - "cache/*"
```

### 5. Security Monitoring

**Login Monitoring:**
- Successful logins
- Failed login attempts
- Invalid user attempts
- Root login tracking

**Authentication Events:**
- SSH access
- sudo command usage
- User changes

**Failed Login Detection:**
- Track by IP address
- Track by username
- Alert on threshold

**Cara Melihat:**
1. Pilih server
2. Tab "Security"
3. Monitor login events dan failed attempts

**Alert Configuration:**
```yaml
# config/config.yaml
security:
  enabled: true
  monitor_root_login: true
  alert_failed_attempts: 5  # Alert after 5 failed attempts
```

### 6. Web Server Monitoring

**Apache Monitoring:**
- Active workers (busy/idle)
- Requests per second
- Bytes per second
- Total accesses
- CPU load

**Nginx Monitoring:**
- Active connections
- Reading/Writing/Waiting states
- Requests handled
- Connection accepts

**Setup Apache:**
```apache
<Location /server-status>
    SetHandler server-status
    Require local
</Location>
```

**Setup Nginx:**
```nginx
location /nginx_status {
    stub_status on;
    access_log off;
    allow 127.0.0.1;
    deny all;
}
```

## API Usage

### Authentication

Semua API request memerlukan API key di header:

```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
     http://your-server:3000/api/servers
```

### Endpoints

#### Get All Servers
```bash
GET /api/servers
```

Response:
```json
{
  "success": true,
  "count": 5,
  "data": [
    {
      "server_id": "uuid",
      "hostname": "server1",
      "status": "online",
      "last_seen": "2024-01-01T12:00:00Z"
    }
  ]
}
```

#### Get Server Metrics
```bash
GET /api/metrics/server/:serverId/latest
```

#### Get Specific Metric Type
```bash
GET /api/metrics/server/:serverId/system
GET /api/metrics/server/:serverId/network
GET /api/metrics/server/:serverId/mysql
```

#### Submit Metrics (from agent)
```bash
POST /api/metrics
Content-Type: application/json
Authorization: Bearer YOUR_API_KEY

{
  "server_id": "uuid",
  "hostname": "server1",
  "metrics_type": "system",
  "data": { ... }
}
```

#### Get Alerts
```bash
GET /api/alerts
GET /api/alerts/server/:serverId
```

#### Create Alert
```bash
POST /api/alerts
Content-Type: application/json

{
  "server_id": "uuid",
  "hostname": "server1",
  "alert_type": "cpu",
  "severity": "warning",
  "title": "High CPU Usage",
  "message": "CPU usage above 80%",
  "value": 85.5,
  "threshold": 80
}
```

## Alerts

### Alert Types

- **cpu**: CPU usage alerts
- **memory**: Memory usage alerts
- **disk**: Disk space alerts
- **network**: Network issues
- **security**: Security events
- **mysql**: Database performance
- **webserver**: Web server issues

### Severity Levels

- **info**: Informational
- **warning**: Warning level
- **critical**: Critical level

### Creating Custom Alerts

```bash
curl -X POST http://your-server:3000/api/alerts \
  -H "Content-Type: application/json" \
  -d '{
    "server_id": "server-uuid",
    "hostname": "web-server-01",
    "alert_type": "cpu",
    "severity": "critical",
    "title": "CPU Critical",
    "message": "CPU usage exceeded 90%",
    "value": 95.5,
    "threshold": 90
  }'
```

## Best Practices

### 1. Monitoring Intervals

Recommended intervals:
```yaml
intervals:
  system: 30        # System metrics every 30s
  network: 30       # Network metrics every 30s
  mysql: 60         # MySQL metrics every 60s
  webserver: 30     # Web server every 30s
  file_changes: 60  # File changes every 60s
  security: 60      # Security events every 60s
```

### 2. Data Retention

- Metrics disimpan selama 30 hari (default)
- Cleanup otomatis via TTL index
- Manual cleanup: `DELETE /api/metrics/cleanup?days=30`

### 3. Resource Usage

**Agent Resource:**
- CPU: < 1%
- RAM: 50-100MB
- Network: Minimal

**API Server Resource:**
- CPU: Depends on server count
- RAM: 512MB minimum
- Disk: Depends on retention period

### 4. Security

**Recommendations:**
- Gunakan HTTPS untuk API server
- Set strong API key
- Limit CORS origin
- Use firewall rules
- Regular updates

**Firewall:**
```bash
# API Server
sudo ufw allow from monitoring-agent-ip to any port 3000

# Restrict MongoDB
sudo ufw deny 27017
```

### 5. Backup

**Database Backup:**
```bash
# Daily backup
mongodump --db monitoring --out /backup/monitoring-$(date +%Y%m%d)

# Restore
mongorestore --db monitoring /backup/monitoring-20240101/monitoring
```

**Config Backup:**
```bash
# Backup agent config
sudo cp /etc/monitoring-agent/config.yaml /backup/

# Backup API config
sudo cp /path/to/api-server/.env /backup/
```

### 6. Monitoring the Monitor

Pastikan monitoring system sendiri berjalan dengan baik:

```bash
# Check agent status
sudo systemctl status monitoring-agent

# Check API server status
sudo systemctl status monitoring-api

# Check MongoDB status
sudo systemctl status mongod

# View logs
sudo journalctl -u monitoring-agent -f
sudo journalctl -u monitoring-api -f
```

### 7. Performance Tuning

**MongoDB Indexes:**
- Indexes otomatis dibuat oleh Mongoose
- Monitor query performance: `db.metrics.explain()`

**Agent Optimization:**
- Adjust intervals sesuai kebutuhan
- Disable monitoring yang tidak diperlukan
- Use exclude patterns untuk file monitoring

**API Server:**
- Enable compression (sudah default)
- Use rate limiting (sudah default)
- Consider load balancer untuk scale

## Troubleshooting Common Issues

### Data tidak update

1. Check agent logs
2. Verify API connectivity
3. Check API key
4. Verify MongoDB connection

### High memory usage

1. Check data retention settings
2. Cleanup old metrics
3. Optimize MongoDB indexes
4. Reduce monitoring intervals

### Slow dashboard

1. Check MongoDB performance
2. Reduce data points untuk grafik
3. Use aggregated metrics
4. Enable caching

## Tips & Tricks

### Custom Monitoring Scripts

Anda bisa extend agent dengan custom monitors:

```python
# monitors/custom_monitor.py
class CustomMonitor:
    def get_metrics(self):
        return {
            'custom_metric': 'value'
        }
```

### API Integration

Integrate dengan tools lain:

```javascript
// Grafana, Prometheus, dll
const metrics = await fetch('http://api/metrics/server/id/latest');
// Process and forward
```

### Automated Actions

Buat script untuk auto-response:

```bash
#!/bin/bash
# Check CPU and restart service if high
cpu=$(curl -s http://api/metrics/server/id/latest | jq '.data.system.cpu.cpu_percent_total')
if (( $(echo "$cpu > 90" | bc -l) )); then
    systemctl restart your-service
fi
```
