"""File system monitoring module."""

import os
import hashlib
import glob
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


class FileChangeHandler(FileSystemEventHandler):
    """Handler for file system events."""

    def __init__(self, callback, exclude_patterns=None):
        self.callback = callback
        self.exclude_patterns = exclude_patterns or []

    def should_ignore(self, path):
        """Check if file should be ignored based on exclude patterns."""
        for pattern in self.exclude_patterns:
            if pattern in path:
                return True
        return False

    def on_created(self, event):
        if not event.is_directory and not self.should_ignore(event.src_path):
            self.callback('created', event.src_path)

    def on_modified(self, event):
        if not event.is_directory and not self.should_ignore(event.src_path):
            self.callback('modified', event.src_path)

    def on_deleted(self, event):
        if not event.is_directory and not self.should_ignore(event.src_path):
            self.callback('deleted', event.src_path)

    def on_moved(self, event):
        if not event.is_directory and not self.should_ignore(event.dest_path):
            self.callback('moved', event.src_path, event.dest_path)


class FileMonitor:
    """Monitor file system changes in specified directories."""

    def __init__(self, config):
        self.config = config
        self.observers = []
        self.changes = []
        self.file_hashes = {}

    def calculate_file_hash(self, filepath):
        """Calculate MD5 hash of a file."""
        try:
            hash_md5 = hashlib.md5()
            with open(filepath, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return None

    def scan_directory(self, path_pattern):
        """Scan directory for files and calculate hashes."""
        files_info = []

        # Expand path patterns (e.g., /home/*/public_html)
        expanded_paths = glob.glob(path_pattern, recursive=True)

        for base_path in expanded_paths:
            if not os.path.exists(base_path):
                continue

            for root, dirs, files in os.walk(base_path):
                for filename in files:
                    filepath = os.path.join(root, filename)

                    # Skip if matches exclude pattern
                    if self.should_exclude(filepath):
                        continue

                    try:
                        stat_info = os.stat(filepath)
                        file_hash = self.calculate_file_hash(filepath)

                        files_info.append({
                            'path': filepath,
                            'size': stat_info.st_size,
                            'modified_time': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                            'hash': file_hash,
                        })

                        # Store hash for change detection
                        self.file_hashes[filepath] = file_hash
                    except (PermissionError, FileNotFoundError):
                        continue

        return files_info

    def should_exclude(self, filepath):
        """Check if file should be excluded."""
        exclude_patterns = self.config.get('exclude_patterns', [])
        for pattern in exclude_patterns:
            if pattern.replace('*', '') in filepath:
                return True
        return False

    def record_change(self, change_type, src_path, dest_path=None):
        """Record a file change event."""
        change_info = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': change_type,
            'path': src_path,
        }

        if dest_path:
            change_info['new_path'] = dest_path

        # Calculate hash for created/modified files
        if change_type in ['created', 'modified'] and os.path.exists(src_path):
            change_info['hash'] = self.calculate_file_hash(src_path)
            change_info['size'] = os.path.getsize(src_path)

        self.changes.append(change_info)

    def start_watching(self):
        """Start watching configured directories."""
        paths = self.config.get('paths', [])
        exclude_patterns = self.config.get('exclude_patterns', [])

        handler = FileChangeHandler(self.record_change, exclude_patterns)

        for path_pattern in paths:
            expanded_paths = glob.glob(path_pattern)

            for path in expanded_paths:
                if os.path.exists(path):
                    observer = Observer()
                    observer.schedule(handler, path, recursive=True)
                    observer.start()
                    self.observers.append(observer)

    def stop_watching(self):
        """Stop all file watchers."""
        for observer in self.observers:
            observer.stop()
            observer.join()

    def get_recent_changes(self, limit=100):
        """Get recent file changes."""
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'changes': self.changes[-limit:],
            'total_changes': len(self.changes),
        }

    def get_directory_stats(self):
        """Get statistics for monitored directories."""
        paths = self.config.get('paths', [])
        stats = []

        for path_pattern in paths:
            expanded_paths = glob.glob(path_pattern)

            for path in expanded_paths:
                if not os.path.exists(path):
                    continue

                total_size = 0
                file_count = 0

                for root, dirs, files in os.walk(path):
                    for filename in files:
                        filepath = os.path.join(root, filename)
                        try:
                            total_size += os.path.getsize(filepath)
                            file_count += 1
                        except (PermissionError, FileNotFoundError):
                            continue

                stats.append({
                    'path': path,
                    'total_size': total_size,
                    'file_count': file_count,
                })

        return {
            'timestamp': datetime.utcnow().isoformat(),
            'directory_stats': stats,
        }

    def get_all_metrics(self):
        """Get all file monitoring metrics."""
        return {
            'recent_changes': self.get_recent_changes(),
            'directory_stats': self.get_directory_stats(),
        }
