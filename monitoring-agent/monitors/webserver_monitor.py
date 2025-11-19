"""Web server monitoring module for Apache and Nginx."""

import re
import requests
import subprocess
from datetime import datetime


class WebServerMonitor:
    """Monitor Apache and Nginx web servers."""

    def __init__(self, config):
        self.config = config
        self.server_type = config.get('type', 'auto')

    def detect_webserver(self):
        """Auto-detect which web server is running."""
        servers = []

        # Check for Apache
        try:
            result = subprocess.run(['systemctl', 'is-active', 'apache2'],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                servers.append('apache')
        except:
            pass

        try:
            result = subprocess.run(['systemctl', 'is-active', 'httpd'],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                servers.append('apache')
        except:
            pass

        # Check for Nginx
        try:
            result = subprocess.run(['systemctl', 'is-active', 'nginx'],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                servers.append('nginx')
        except:
            pass

        return servers

    def get_apache_status(self):
        """Get Apache server status."""
        try:
            status_url = self.config.get('apache_status_url', 'http://localhost/server-status')

            # Try to get machine-readable format
            response = requests.get(f"{status_url}?auto", timeout=5)

            if response.status_code != 200:
                return {'error': f'Cannot access Apache status page: {response.status_code}'}

            # Parse Apache status
            status_data = {}
            for line in response.text.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    status_data[key.strip()] = value.strip()

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'server_type': 'apache',
                'total_accesses': int(status_data.get('Total Accesses', 0)),
                'total_kbytes': int(status_data.get('Total kBytes', 0)),
                'cpu_load': float(status_data.get('CPULoad', 0)),
                'uptime': int(status_data.get('Uptime', 0)),
                'requests_per_sec': float(status_data.get('ReqPerSec', 0)),
                'bytes_per_sec': float(status_data.get('BytesPerSec', 0)),
                'bytes_per_request': float(status_data.get('BytesPerReq', 0)),
                'busy_workers': int(status_data.get('BusyWorkers', 0)),
                'idle_workers': int(status_data.get('IdleWorkers', 0)),
                'scoreboard': status_data.get('Scoreboard', ''),
            }
        except requests.RequestException as e:
            return {'error': f'Cannot connect to Apache: {str(e)}'}
        except Exception as e:
            return {'error': str(e)}

    def get_nginx_status(self):
        """Get Nginx server status."""
        try:
            status_url = self.config.get('nginx_status_url', 'http://localhost/nginx_status')

            response = requests.get(status_url, timeout=5)

            if response.status_code != 200:
                return {'error': f'Cannot access Nginx status page: {response.status_code}'}

            # Parse Nginx status
            text = response.text

            # Extract metrics using regex
            active_match = re.search(r'Active connections:\s+(\d+)', text)
            server_matches = re.search(r'server accepts handled requests\s+(\d+)\s+(\d+)\s+(\d+)', text)
            reading_match = re.search(r'Reading:\s+(\d+)', text)
            writing_match = re.search(r'Writing:\s+(\d+)', text)
            waiting_match = re.search(r'Waiting:\s+(\d+)', text)

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'server_type': 'nginx',
                'active_connections': int(active_match.group(1)) if active_match else 0,
                'accepts': int(server_matches.group(1)) if server_matches else 0,
                'handled': int(server_matches.group(2)) if server_matches else 0,
                'requests': int(server_matches.group(3)) if server_matches else 0,
                'reading': int(reading_match.group(1)) if reading_match else 0,
                'writing': int(writing_match.group(1)) if writing_match else 0,
                'waiting': int(waiting_match.group(1)) if waiting_match else 0,
            }
        except requests.RequestException as e:
            return {'error': f'Cannot connect to Nginx: {str(e)}'}
        except Exception as e:
            return {'error': str(e)}

    def get_service_status(self, service_name):
        """Get systemd service status."""
        try:
            result = subprocess.run(
                ['systemctl', 'show', service_name, '--no-page'],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode != 0:
                return {'error': f'Service {service_name} not found'}

            status = {}
            for line in result.stdout.split('\n'):
                if '=' in line:
                    key, value = line.split('=', 1)
                    status[key] = value

            return {
                'service': service_name,
                'active_state': status.get('ActiveState', 'unknown'),
                'sub_state': status.get('SubState', 'unknown'),
                'memory_current': int(status.get('MemoryCurrent', 0)),
                'cpu_usage_nsec': int(status.get('CPUUsageNSec', 0)),
                'restart_count': int(status.get('NRestarts', 0)),
            }
        except Exception as e:
            return {'error': str(e)}

    def get_all_metrics(self):
        """Get all web server metrics."""
        if self.server_type == 'auto':
            detected_servers = self.detect_webserver()
        else:
            detected_servers = [self.server_type]

        metrics = {
            'timestamp': datetime.utcnow().isoformat(),
            'detected_servers': detected_servers,
        }

        # Get metrics for each detected server
        if 'apache' in detected_servers:
            metrics['apache'] = self.get_apache_status()
            metrics['apache_service'] = self.get_service_status('apache2')
            if 'error' in metrics['apache_service']:
                metrics['apache_service'] = self.get_service_status('httpd')

        if 'nginx' in detected_servers:
            metrics['nginx'] = self.get_nginx_status()
            metrics['nginx_service'] = self.get_service_status('nginx')

        return metrics
