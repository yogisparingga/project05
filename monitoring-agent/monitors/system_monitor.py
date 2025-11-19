"""System monitoring module for CPU, RAM, and Disk metrics."""

import psutil
import platform
from datetime import datetime


class SystemMonitor:
    """Monitor system resources like CPU, RAM, and Disk."""

    def __init__(self):
        self.cpu_count = psutil.cpu_count()
        self.cpu_count_logical = psutil.cpu_count(logical=True)

    def get_cpu_metrics(self):
        """Get CPU usage and load metrics."""
        try:
            cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
            cpu_freq = psutil.cpu_freq()
            load_avg = psutil.getloadavg() if hasattr(psutil, 'getloadavg') else (0, 0, 0)

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'cpu_percent_total': psutil.cpu_percent(interval=0.1),
                'cpu_percent_per_core': cpu_percent,
                'cpu_count_physical': self.cpu_count,
                'cpu_count_logical': self.cpu_count_logical,
                'cpu_freq_current': cpu_freq.current if cpu_freq else 0,
                'cpu_freq_min': cpu_freq.min if cpu_freq else 0,
                'cpu_freq_max': cpu_freq.max if cpu_freq else 0,
                'load_average_1min': load_avg[0],
                'load_average_5min': load_avg[1],
                'load_average_15min': load_avg[2],
            }
        except Exception as e:
            return {'error': str(e)}

    def get_memory_metrics(self):
        """Get RAM and Swap memory metrics."""
        try:
            mem = psutil.virtual_memory()
            swap = psutil.swap_memory()

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'ram_total': mem.total,
                'ram_available': mem.available,
                'ram_used': mem.used,
                'ram_free': mem.free,
                'ram_percent': mem.percent,
                'ram_cached': getattr(mem, 'cached', 0),
                'ram_buffers': getattr(mem, 'buffers', 0),
                'swap_total': swap.total,
                'swap_used': swap.used,
                'swap_free': swap.free,
                'swap_percent': swap.percent,
            }
        except Exception as e:
            return {'error': str(e)}

    def get_disk_metrics(self):
        """Get disk usage and I/O metrics."""
        try:
            partitions = psutil.disk_partitions()
            disk_usage = []

            for partition in partitions:
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disk_usage.append({
                        'device': partition.device,
                        'mountpoint': partition.mountpoint,
                        'fstype': partition.fstype,
                        'total': usage.total,
                        'used': usage.used,
                        'free': usage.free,
                        'percent': usage.percent,
                    })
                except PermissionError:
                    continue

            # Disk I/O counters
            disk_io = psutil.disk_io_counters()

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'partitions': disk_usage,
                'io_read_count': disk_io.read_count if disk_io else 0,
                'io_write_count': disk_io.write_count if disk_io else 0,
                'io_read_bytes': disk_io.read_bytes if disk_io else 0,
                'io_write_bytes': disk_io.write_bytes if disk_io else 0,
                'io_read_time': disk_io.read_time if disk_io else 0,
                'io_write_time': disk_io.write_time if disk_io else 0,
            }
        except Exception as e:
            return {'error': str(e)}

    def get_all_metrics(self):
        """Get all system metrics."""
        return {
            'cpu': self.get_cpu_metrics(),
            'memory': self.get_memory_metrics(),
            'disk': self.get_disk_metrics(),
            'system_info': {
                'platform': platform.system(),
                'platform_release': platform.release(),
                'platform_version': platform.version(),
                'architecture': platform.machine(),
                'hostname': platform.node(),
                'processor': platform.processor(),
            }
        }
