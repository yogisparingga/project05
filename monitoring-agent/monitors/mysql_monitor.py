"""MySQL database monitoring module."""

import mysql.connector
from mysql.connector import Error
from datetime import datetime


class MySQLMonitor:
    """Monitor MySQL database performance and queries."""

    def __init__(self, config):
        self.config = config
        self.connection = None

    def connect(self):
        """Establish MySQL connection."""
        try:
            self.connection = mysql.connector.connect(
                host=self.config.get('host', 'localhost'),
                port=self.config.get('port', 3306),
                user=self.config.get('user'),
                password=self.config.get('password'),
            )
            return True
        except Error as e:
            print(f"Error connecting to MySQL: {e}")
            return False

    def disconnect(self):
        """Close MySQL connection."""
        if self.connection and self.connection.is_connected():
            self.connection.close()

    def get_status_variables(self):
        """Get MySQL status variables."""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return {'error': 'Cannot connect to MySQL'}

            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("SHOW GLOBAL STATUS")
            status_vars = {row['Variable_name']: row['Value'] for row in cursor.fetchall()}
            cursor.close()

            # Extract key metrics
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'connections': int(status_vars.get('Threads_connected', 0)),
                'max_connections': int(status_vars.get('Max_used_connections', 0)),
                'queries': int(status_vars.get('Queries', 0)),
                'slow_queries': int(status_vars.get('Slow_queries', 0)),
                'opened_tables': int(status_vars.get('Opened_tables', 0)),
                'table_locks_waited': int(status_vars.get('Table_locks_waited', 0)),
                'table_locks_immediate': int(status_vars.get('Table_locks_immediate', 0)),
                'innodb_buffer_pool_reads': int(status_vars.get('Innodb_buffer_pool_reads', 0)),
                'innodb_buffer_pool_read_requests': int(status_vars.get('Innodb_buffer_pool_read_requests', 0)),
                'bytes_received': int(status_vars.get('Bytes_received', 0)),
                'bytes_sent': int(status_vars.get('Bytes_sent', 0)),
                'uptime': int(status_vars.get('Uptime', 0)),
                'threads_running': int(status_vars.get('Threads_running', 0)),
                'threads_cached': int(status_vars.get('Threads_cached', 0)),
                'threads_created': int(status_vars.get('Threads_created', 0)),
            }
        except Error as e:
            return {'error': str(e)}

    def get_process_list(self):
        """Get current MySQL processes."""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return {'error': 'Cannot connect to MySQL'}

            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("SHOW FULL PROCESSLIST")
            processes = cursor.fetchall()
            cursor.close()

            active_queries = []
            for proc in processes:
                if proc['Command'] != 'Sleep':
                    active_queries.append({
                        'id': proc['Id'],
                        'user': proc['User'],
                        'host': proc['Host'],
                        'db': proc['db'],
                        'command': proc['Command'],
                        'time': proc['Time'],
                        'state': proc['State'],
                        'info': proc['Info'][:200] if proc['Info'] else None,  # Limit query length
                    })

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'total_processes': len(processes),
                'active_queries': active_queries,
            }
        except Error as e:
            return {'error': str(e)}

    def get_slow_queries(self):
        """Get slow query log analysis."""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return {'error': 'Cannot connect to MySQL'}

            cursor = self.connection.cursor(dictionary=True)

            # Check if slow query log is enabled
            cursor.execute("SHOW VARIABLES LIKE 'slow_query_log'")
            slow_log_status = cursor.fetchone()

            cursor.execute("SHOW VARIABLES LIKE 'long_query_time'")
            long_query_time = cursor.fetchone()

            # Get slow query stats from performance schema if available
            slow_queries = []
            try:
                cursor.execute("""
                    SELECT
                        DIGEST_TEXT as query,
                        COUNT_STAR as exec_count,
                        AVG_TIMER_WAIT/1000000000000 as avg_time,
                        MAX_TIMER_WAIT/1000000000000 as max_time,
                        SUM_ROWS_EXAMINED as rows_examined,
                        SUM_ROWS_SENT as rows_sent
                    FROM performance_schema.events_statements_summary_by_digest
                    WHERE AVG_TIMER_WAIT > %s * 1000000000000
                    ORDER BY AVG_TIMER_WAIT DESC
                    LIMIT 20
                """, (self.config.get('slow_query_time', 2),))
                slow_queries = cursor.fetchall()
            except Error:
                pass  # Performance schema might not be enabled

            cursor.close()

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'slow_log_enabled': slow_log_status['Value'] if slow_log_status else 'OFF',
                'long_query_time': float(long_query_time['Value']) if long_query_time else 10,
                'slow_queries': slow_queries,
            }
        except Error as e:
            return {'error': str(e)}

    def get_database_sizes(self):
        """Get database and table sizes."""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return {'error': 'Cannot connect to MySQL'}

            cursor = self.connection.cursor(dictionary=True)

            # Get database sizes
            cursor.execute("""
                SELECT
                    table_schema as 'database',
                    SUM(data_length + index_length) as 'size',
                    SUM(data_length) as 'data_size',
                    SUM(index_length) as 'index_size',
                    COUNT(*) as 'table_count'
                FROM information_schema.TABLES
                GROUP BY table_schema
                ORDER BY size DESC
            """)
            database_sizes = cursor.fetchall()

            cursor.close()

            return {
                'timestamp': datetime.utcnow().isoformat(),
                'databases': database_sizes,
            }
        except Error as e:
            return {'error': str(e)}

    def get_all_metrics(self):
        """Get all MySQL metrics."""
        metrics = {
            'status': self.get_status_variables(),
            'processes': self.get_process_list(),
            'slow_queries': self.get_slow_queries(),
            'database_sizes': self.get_database_sizes(),
        }

        self.disconnect()
        return metrics
