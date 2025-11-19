#!/usr/bin/env python3
"""
Main monitoring agent that collects metrics and sends to API server.
"""

import os
import sys
import yaml
import time
import socket
import uuid
import logging
import argparse
import requests
import schedule
from datetime import datetime
from pathlib import Path

# Import monitors
from monitors.system_monitor import SystemMonitor
from monitors.network_monitor import NetworkMonitor
from monitors.mysql_monitor import MySQLMonitor
from monitors.file_monitor import FileMonitor
from monitors.security_monitor import SecurityMonitor
from monitors.webserver_monitor import WebServerMonitor


class MonitoringAgent:
    """Main monitoring agent class."""

    def __init__(self, config_path='config/config.yaml'):
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.server_id = self.get_server_id()
        self.hostname = self.get_hostname()

        # Initialize monitors
        self.system_monitor = SystemMonitor()
        self.network_monitor = NetworkMonitor()

        # Initialize optional monitors
        if self.config.get('mysql', {}).get('enabled', False):
            self.mysql_monitor = MySQLMonitor(self.config['mysql'])
        else:
            self.mysql_monitor = None

        if self.config.get('file_monitoring', {}).get('enabled', False):
            self.file_monitor = FileMonitor(self.config['file_monitoring'])
            self.file_monitor.start_watching()
        else:
            self.file_monitor = None

        if self.config.get('security', {}).get('enabled', False):
            self.security_monitor = SecurityMonitor(self.config['security'])
        else:
            self.security_monitor = None

        if self.config.get('webserver', {}).get('enabled', False):
            self.webserver_monitor = WebServerMonitor(self.config['webserver'])
        else:
            self.webserver_monitor = None

        self.logger.info(f"Monitoring agent initialized for server: {self.hostname} ({self.server_id})")

    def load_config(self, config_path):
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            print(f"Config file not found: {config_path}")
            sys.exit(1)

    def setup_logging(self):
        """Setup logging configuration."""
        log_level = self.config.get('logging', {}).get('level', 'INFO')
        log_file = self.config.get('logging', {}).get('file', '/var/log/monitoring-agent.log')

        # Create log directory if it doesn't exist
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            try:
                os.makedirs(log_dir)
            except PermissionError:
                log_file = 'monitoring-agent.log'  # Fallback to current directory

        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger('MonitoringAgent')

    def get_server_id(self):
        """Get or generate server ID."""
        server_id = self.config.get('server', {}).get('server_id', '')

        if not server_id:
            # Try to get from file
            id_file = Path.home() / '.monitoring-agent-id'
            if id_file.exists():
                server_id = id_file.read_text().strip()
            else:
                # Generate new ID
                server_id = str(uuid.uuid4())
                try:
                    id_file.write_text(server_id)
                except:
                    pass

        return server_id

    def get_hostname(self):
        """Get server hostname."""
        hostname = self.config.get('server', {}).get('hostname', '')
        if not hostname:
            hostname = socket.gethostname()
        return hostname

    def send_metrics(self, metrics_type, data):
        """Send metrics to API server."""
        api_url = self.config.get('api_server', {}).get('url')
        api_key = self.config.get('api_server', {}).get('api_key')

        if not api_url:
            self.logger.warning("API server URL not configured")
            return False

        # Prepare payload
        payload = {
            'server_id': self.server_id,
            'hostname': self.hostname,
            'metrics_type': metrics_type,
            'timestamp': datetime.utcnow().isoformat(),
            'data': data,
        }

        try:
            headers = {'Content-Type': 'application/json'}
            if api_key:
                headers['Authorization'] = f'Bearer {api_key}'

            response = requests.post(
                f"{api_url}/api/metrics",
                json=payload,
                headers=headers,
                timeout=10
            )

            if response.status_code in [200, 201]:
                self.logger.debug(f"Successfully sent {metrics_type} metrics")
                return True
            else:
                self.logger.error(f"Failed to send metrics: {response.status_code} - {response.text}")
                return False

        except requests.RequestException as e:
            self.logger.error(f"Error sending metrics: {str(e)}")
            return False

    def collect_system_metrics(self):
        """Collect and send system metrics."""
        self.logger.info("Collecting system metrics...")
        try:
            metrics = self.system_monitor.get_all_metrics()
            self.send_metrics('system', metrics)
        except Exception as e:
            self.logger.error(f"Error collecting system metrics: {str(e)}")

    def collect_network_metrics(self):
        """Collect and send network metrics."""
        self.logger.info("Collecting network metrics...")
        try:
            metrics = self.network_monitor.get_all_metrics()
            self.send_metrics('network', metrics)
        except Exception as e:
            self.logger.error(f"Error collecting network metrics: {str(e)}")

    def collect_mysql_metrics(self):
        """Collect and send MySQL metrics."""
        if not self.mysql_monitor:
            return

        self.logger.info("Collecting MySQL metrics...")
        try:
            metrics = self.mysql_monitor.get_all_metrics()
            self.send_metrics('mysql', metrics)
        except Exception as e:
            self.logger.error(f"Error collecting MySQL metrics: {str(e)}")

    def collect_file_metrics(self):
        """Collect and send file monitoring metrics."""
        if not self.file_monitor:
            return

        self.logger.info("Collecting file monitoring metrics...")
        try:
            metrics = self.file_monitor.get_all_metrics()
            self.send_metrics('files', metrics)
        except Exception as e:
            self.logger.error(f"Error collecting file metrics: {str(e)}")

    def collect_security_metrics(self):
        """Collect and send security metrics."""
        if not self.security_monitor:
            return

        self.logger.info("Collecting security metrics...")
        try:
            metrics = self.security_monitor.get_all_metrics()
            self.send_metrics('security', metrics)
        except Exception as e:
            self.logger.error(f"Error collecting security metrics: {str(e)}")

    def collect_webserver_metrics(self):
        """Collect and send web server metrics."""
        if not self.webserver_monitor:
            return

        self.logger.info("Collecting web server metrics...")
        try:
            metrics = self.webserver_monitor.get_all_metrics()
            self.send_metrics('webserver', metrics)
        except Exception as e:
            self.logger.error(f"Error collecting web server metrics: {str(e)}")

    def schedule_jobs(self):
        """Schedule monitoring jobs."""
        intervals = self.config.get('intervals', {})

        # Schedule system monitoring
        system_interval = intervals.get('system', 30)
        schedule.every(system_interval).seconds.do(self.collect_system_metrics)

        # Schedule network monitoring
        network_interval = intervals.get('network', 30)
        schedule.every(network_interval).seconds.do(self.collect_network_metrics)

        # Schedule MySQL monitoring
        if self.mysql_monitor:
            mysql_interval = intervals.get('mysql', 60)
            schedule.every(mysql_interval).seconds.do(self.collect_mysql_metrics)

        # Schedule file monitoring
        if self.file_monitor:
            file_interval = intervals.get('file_changes', 60)
            schedule.every(file_interval).seconds.do(self.collect_file_metrics)

        # Schedule security monitoring
        if self.security_monitor:
            security_interval = intervals.get('security', 60)
            schedule.every(security_interval).seconds.do(self.collect_security_metrics)

        # Schedule web server monitoring
        if self.webserver_monitor:
            webserver_interval = intervals.get('webserver', 30)
            schedule.every(webserver_interval).seconds.do(self.collect_webserver_metrics)

    def run(self):
        """Run the monitoring agent."""
        self.logger.info("Starting monitoring agent...")

        # Schedule all jobs
        self.schedule_jobs()

        # Run initial collection
        self.collect_system_metrics()
        self.collect_network_metrics()

        # Main loop
        try:
            while True:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Shutting down monitoring agent...")
            if self.file_monitor:
                self.file_monitor.stop_watching()
            sys.exit(0)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Server Monitoring Agent')
    parser.add_argument('--config', default='config/config.yaml', help='Path to config file')
    parser.add_argument('--test', action='store_true', help='Run in test mode (collect once and exit)')

    args = parser.parse_args()

    agent = MonitoringAgent(config_path=args.config)

    if args.test:
        print("Running in test mode...")
        agent.collect_system_metrics()
        agent.collect_network_metrics()
        if agent.mysql_monitor:
            agent.collect_mysql_metrics()
        if agent.security_monitor:
            agent.collect_security_metrics()
        if agent.webserver_monitor:
            agent.collect_webserver_metrics()
        print("Test completed!")
    else:
        agent.run()


if __name__ == '__main__':
    main()
