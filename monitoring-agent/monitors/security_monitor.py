"""Security monitoring module for auth logs and login attempts."""

import re
import os
from datetime import datetime, timedelta
from collections import defaultdict


class SecurityMonitor:
    """Monitor security events like login attempts and auth logs."""

    def __init__(self, config):
        self.config = config
        self.log_files = config.get('log_files', ['/var/log/auth.log', '/var/log/secure'])
        self.last_position = {}

    def get_available_log_file(self):
        """Get the first available log file."""
        for log_file in self.log_files:
            if os.path.exists(log_file):
                return log_file
        return None

    def parse_auth_log(self, log_file, lookback_minutes=60):
        """Parse authentication log file."""
        if not os.path.exists(log_file):
            return []

        events = []
        cutoff_time = datetime.now() - timedelta(minutes=lookback_minutes)

        try:
            # Get file size and last read position
            current_size = os.path.getsize(log_file)
            last_pos = self.last_position.get(log_file, 0)

            # If file was rotated, start from beginning
            if current_size < last_pos:
                last_pos = 0

            with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                f.seek(last_pos)
                lines = f.readlines()
                self.last_position[log_file] = f.tell()

            for line in lines:
                event = self.parse_log_line(line)
                if event:
                    events.append(event)

        except (PermissionError, FileNotFoundError) as e:
            return [{'error': f'Cannot read log file: {str(e)}'}]

        return events

    def parse_log_line(self, line):
        """Parse a single log line."""
        event = {}

        # SSH login patterns
        if 'Accepted password' in line or 'Accepted publickey' in line:
            match = re.search(r'Accepted (\w+) for (\w+) from ([\d.]+)', line)
            if match:
                event = {
                    'timestamp': self.extract_timestamp(line),
                    'type': 'login_success',
                    'method': match.group(1),
                    'user': match.group(2),
                    'ip': match.group(3),
                    'raw': line.strip(),
                }

        # Failed login attempts
        elif 'Failed password' in line:
            match = re.search(r'Failed password for (\w+) from ([\d.]+)', line)
            if match:
                event = {
                    'timestamp': self.extract_timestamp(line),
                    'type': 'login_failed',
                    'user': match.group(1),
                    'ip': match.group(2),
                    'raw': line.strip(),
                }

        # Invalid user attempts
        elif 'Invalid user' in line:
            match = re.search(r'Invalid user (\w+) from ([\d.]+)', line)
            if match:
                event = {
                    'timestamp': self.extract_timestamp(line),
                    'type': 'invalid_user',
                    'user': match.group(1),
                    'ip': match.group(2),
                    'raw': line.strip(),
                }

        # Root login attempts
        elif 'ROOT LOGIN' in line or 'root' in line.lower():
            if 'session opened' in line.lower() or 'accepted' in line.lower():
                event = {
                    'timestamp': self.extract_timestamp(line),
                    'type': 'root_login',
                    'raw': line.strip(),
                }

        # sudo usage
        elif 'sudo:' in line and 'COMMAND=' in line:
            match = re.search(r'sudo:\s+(\w+).*COMMAND=(.+)$', line)
            if match:
                event = {
                    'timestamp': self.extract_timestamp(line),
                    'type': 'sudo_command',
                    'user': match.group(1),
                    'command': match.group(2).strip(),
                    'raw': line.strip(),
                }

        return event if event else None

    def extract_timestamp(self, line):
        """Extract timestamp from log line."""
        # Try to extract common syslog timestamp format
        match = re.match(r'(\w+\s+\d+\s+\d+:\d+:\d+)', line)
        if match:
            try:
                # Parse timestamp (note: syslog doesn't include year)
                current_year = datetime.now().year
                timestamp_str = f"{current_year} {match.group(1)}"
                return datetime.strptime(timestamp_str, "%Y %b %d %H:%M:%S").isoformat()
            except:
                pass

        return datetime.now().isoformat()

    def get_failed_login_summary(self, events):
        """Summarize failed login attempts."""
        failed_by_ip = defaultdict(int)
        failed_by_user = defaultdict(int)

        for event in events:
            if event.get('type') in ['login_failed', 'invalid_user']:
                ip = event.get('ip', 'unknown')
                user = event.get('user', 'unknown')
                failed_by_ip[ip] += 1
                failed_by_user[user] += 1

        return {
            'by_ip': dict(sorted(failed_by_ip.items(), key=lambda x: x[1], reverse=True)[:20]),
            'by_user': dict(sorted(failed_by_user.items(), key=lambda x: x[1], reverse=True)[:20]),
            'total_failed': sum(failed_by_ip.values()),
        }

    def get_root_activity(self, events):
        """Get root user activity."""
        root_events = [e for e in events if 'root' in e.get('user', '').lower() or e.get('type') == 'root_login']

        return {
            'total_root_events': len(root_events),
            'recent_events': root_events[-20:],  # Last 20 events
        }

    def get_all_metrics(self):
        """Get all security metrics."""
        log_file = self.get_available_log_file()

        if not log_file:
            return {
                'error': 'No accessible log files found',
                'checked_files': self.log_files,
            }

        events = self.parse_auth_log(log_file, lookback_minutes=60)

        return {
            'timestamp': datetime.utcnow().isoformat(),
            'log_file': log_file,
            'total_events': len(events),
            'recent_events': events[-50:],  # Last 50 events
            'failed_login_summary': self.get_failed_login_summary(events),
            'root_activity': self.get_root_activity(events),
        }
