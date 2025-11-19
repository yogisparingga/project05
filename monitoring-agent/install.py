#!/usr/bin/env python3
"""
Installation script for monitoring agent.
"""

import os
import sys
import argparse
import subprocess
import shutil
from pathlib import Path


def check_root():
    """Check if running as root."""
    if os.geteuid() != 0:
        print("This script must be run as root (use sudo)")
        sys.exit(1)


def install_dependencies():
    """Install Python dependencies."""
    print("Installing Python dependencies...")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'],
                      check=True)
        print("✓ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install dependencies: {e}")
        return False


def create_directories():
    """Create necessary directories."""
    print("Creating directories...")
    dirs = [
        '/etc/monitoring-agent',
        '/var/log/monitoring-agent',
        '/usr/local/bin',
    ]

    for directory in dirs:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created {directory}")


def copy_files():
    """Copy agent files to system locations."""
    print("Copying files...")

    # Copy config
    if not os.path.exists('/etc/monitoring-agent/config.yaml'):
        shutil.copy('config/config.yaml', '/etc/monitoring-agent/config.yaml')
        print("✓ Copied config to /etc/monitoring-agent/config.yaml")
    else:
        print("⚠ Config already exists, skipping")

    # Copy agent script
    shutil.copy('agent.py', '/usr/local/bin/monitoring-agent')
    os.chmod('/usr/local/bin/monitoring-agent', 0o755)
    print("✓ Copied agent to /usr/local/bin/monitoring-agent")

    # Copy monitors directory
    if os.path.exists('/usr/local/lib/monitoring-agent'):
        shutil.rmtree('/usr/local/lib/monitoring-agent')

    shutil.copytree('monitors', '/usr/local/lib/monitoring-agent/monitors')
    print("✓ Copied monitors to /usr/local/lib/monitoring-agent/")


def create_systemd_service():
    """Create systemd service file."""
    print("Creating systemd service...")

    service_content = """[Unit]
Description=Server Monitoring Agent
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/usr/local/lib/monitoring-agent
Environment="PYTHONPATH=/usr/local/lib/monitoring-agent"
ExecStart=/usr/bin/python3 /usr/local/bin/monitoring-agent --config /etc/monitoring-agent/config.yaml
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""

    service_path = '/etc/systemd/system/monitoring-agent.service'
    with open(service_path, 'w') as f:
        f.write(service_content)

    print("✓ Created systemd service file")

    # Reload systemd
    subprocess.run(['systemctl', 'daemon-reload'], check=True)
    print("✓ Reloaded systemd")


def configure_mysql_user():
    """Guide user to configure MySQL monitoring user."""
    print("\n" + "="*60)
    print("MySQL Monitoring Configuration")
    print("="*60)
    print("\nTo enable MySQL monitoring, create a monitoring user:")
    print("\nMySQL commands:")
    print("  CREATE USER 'monitoring_user'@'localhost' IDENTIFIED BY 'your_password';")
    print("  GRANT PROCESS, REPLICATION CLIENT, SELECT ON *.* TO 'monitoring_user'@'localhost';")
    print("  FLUSH PRIVILEGES;")
    print("\nThen update /etc/monitoring-agent/config.yaml with the credentials.")
    print("="*60 + "\n")


def configure_webserver_status():
    """Guide user to configure web server status pages."""
    print("\n" + "="*60)
    print("Web Server Monitoring Configuration")
    print("="*60)
    print("\nFor Apache, enable mod_status:")
    print("  a2enmod status")
    print("  Add to Apache config:")
    print("    <Location /server-status>")
    print("      SetHandler server-status")
    print("      Require local")
    print("    </Location>")
    print("\nFor Nginx, add to config:")
    print("  location /nginx_status {")
    print("    stub_status on;")
    print("    access_log off;")
    print("    allow 127.0.0.1;")
    print("    deny all;")
    print("  }")
    print("="*60 + "\n")


def update_config(api_url, api_key):
    """Update configuration with provided values."""
    config_path = '/etc/monitoring-agent/config.yaml'

    if api_url or api_key:
        print(f"Updating configuration...")

        with open(config_path, 'r') as f:
            content = f.read()

        if api_url:
            content = content.replace('url: "http://localhost:3000"', f'url: "{api_url}"')
            print(f"✓ Updated API URL to {api_url}")

        if api_key:
            content = content.replace('api_key: "your-api-key-here"', f'api_key: "{api_key}"')
            print(f"✓ Updated API key")

        with open(config_path, 'w') as f:
            f.write(content)


def main():
    """Main installation function."""
    parser = argparse.ArgumentParser(description='Install Server Monitoring Agent')
    parser.add_argument('--server-url', help='API server URL')
    parser.add_argument('--api-key', help='API key for authentication')
    parser.add_argument('--enable', action='store_true', help='Enable and start the service')

    args = parser.parse_args()

    print("="*60)
    print("Server Monitoring Agent - Installation")
    print("="*60 + "\n")

    check_root()

    # Install dependencies
    if not install_dependencies():
        sys.exit(1)

    # Create directories
    create_directories()

    # Copy files
    copy_files()

    # Create systemd service
    create_systemd_service()

    # Update configuration
    update_config(args.server_url, args.api_key)

    # Show additional configuration steps
    configure_mysql_user()
    configure_webserver_status()

    # Enable and start service if requested
    if args.enable:
        print("Enabling and starting service...")
        subprocess.run(['systemctl', 'enable', 'monitoring-agent'], check=True)
        subprocess.run(['systemctl', 'start', 'monitoring-agent'], check=True)
        print("✓ Service enabled and started")

        # Show status
        subprocess.run(['systemctl', 'status', 'monitoring-agent', '--no-pager'])

    print("\n" + "="*60)
    print("Installation completed!")
    print("="*60)
    print("\nNext steps:")
    print("1. Edit configuration: /etc/monitoring-agent/config.yaml")
    print("2. Start the service: systemctl start monitoring-agent")
    print("3. Enable on boot: systemctl enable monitoring-agent")
    print("4. Check status: systemctl status monitoring-agent")
    print("5. View logs: journalctl -u monitoring-agent -f")
    print("="*60 + "\n")


if __name__ == '__main__':
    main()
