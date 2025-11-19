"""Network monitoring module for traffic and connection metrics."""

import psutil
from datetime import datetime
from collections import defaultdict


class NetworkMonitor:
    """Monitor network traffic, connections, and interface statistics."""

    def __init__(self):
        self.last_io_counters = None

    def get_network_io(self):
        """Get network I/O statistics."""
        try:
            io_counters = psutil.net_io_counters(pernic=True)

            network_data = {}
            for interface, stats in io_counters.items():
                network_data[interface] = {
                    'bytes_sent': stats.bytes_sent,
                    'bytes_recv': stats.bytes_recv,
                    'packets_sent': stats.packets_sent,
                    'packets_recv': stats.packets_recv,
                    'errin': stats.errin,
                    'errout': stats.errout,
                    'dropin': stats.dropin,
                    'dropout': stats.dropout,
                }

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'interfaces': network_data,
                'total': {
                    'bytes_sent': psutil.net_io_counters().bytes_sent,
                    'bytes_recv': psutil.net_io_counters().bytes_recv,
                    'packets_sent': psutil.net_io_counters().packets_sent,
                    'packets_recv': psutil.net_io_counters().packets_recv,
                }
            }
        except Exception as e:
            return {'error': str(e)}

    def get_connections(self):
        """Get active network connections."""
        try:
            connections = psutil.net_connections(kind='inet')

            conn_stats = {
                'ESTABLISHED': 0,
                'LISTEN': 0,
                'TIME_WAIT': 0,
                'CLOSE_WAIT': 0,
                'SYN_SENT': 0,
                'SYN_RECV': 0,
                'FIN_WAIT1': 0,
                'FIN_WAIT2': 0,
                'CLOSING': 0,
                'LAST_ACK': 0,
                'NONE': 0,
            }

            connection_details = []

            for conn in connections:
                status = conn.status if hasattr(conn, 'status') else 'NONE'
                if status in conn_stats:
                    conn_stats[status] += 1

                # Get process info if available
                try:
                    process = psutil.Process(conn.pid) if conn.pid else None
                    process_name = process.name() if process else 'unknown'
                except:
                    process_name = 'unknown'

                if conn.laddr:
                    connection_details.append({
                        'local_address': f"{conn.laddr.ip}:{conn.laddr.port}",
                        'remote_address': f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else None,
                        'status': status,
                        'pid': conn.pid,
                        'process': process_name,
                    })

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'connection_stats': conn_stats,
                'total_connections': len(connections),
                'active_connections': connection_details[:100],  # Limit to first 100
            }
        except Exception as e:
            return {'error': str(e)}

    def get_interface_addresses(self):
        """Get network interface addresses."""
        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()

            interfaces = {}
            for interface, addr_list in addrs.items():
                interfaces[interface] = {
                    'addresses': [],
                    'is_up': stats[interface].isup if interface in stats else False,
                    'speed': stats[interface].speed if interface in stats else 0,
                    'mtu': stats[interface].mtu if interface in stats else 0,
                }

                for addr in addr_list:
                    interfaces[interface]['addresses'].append({
                        'family': str(addr.family),
                        'address': addr.address,
                        'netmask': addr.netmask,
                        'broadcast': addr.broadcast,
                    })

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'interfaces': interfaces,
            }
        except Exception as e:
            return {'error': str(e)}

    def get_all_metrics(self):
        """Get all network metrics."""
        return {
            'network_io': self.get_network_io(),
            'connections': self.get_connections(),
            'interfaces': self.get_interface_addresses(),
        }
