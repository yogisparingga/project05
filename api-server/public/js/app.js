// API base URL
const API_URL = '/api';

// Global state
let currentServer = null;
let charts = {};
let refreshInterval = null;

// Initialize dashboard
document.addEventListener('DOMContentLoaded', () => {
    loadServers();
    startAutoRefresh();
});

// Load all servers
async function loadServers() {
    try {
        const response = await fetch(`${API_URL}/servers`);
        const result = await response.json();

        if (result.success) {
            displayServers(result.data);
            updateHeaderStats(result.data);
        }
    } catch (error) {
        console.error('Error loading servers:', error);
        document.getElementById('serversList').innerHTML = '<p class="error">Failed to load servers</p>';
    }
}

// Display servers in grid
function displayServers(servers) {
    const container = document.getElementById('serversList');

    if (servers.length === 0) {
        container.innerHTML = '<p>No servers found</p>';
        return;
    }

    container.innerHTML = servers.map(server => `
        <div class="server-card ${server.status}" onclick="loadServerDetails('${server.server_id}', '${server.hostname}')">
            <h3>${server.hostname}</h3>
            <span class="server-status ${server.status}">${server.status}</span>
            <div class="server-info">
                <p><strong>Platform:</strong> ${server.system_info?.platform || 'N/A'}</p>
                <p><strong>Last Seen:</strong> ${formatDate(server.last_seen)}</p>
                <p><strong>Server ID:</strong> ${server.server_id.substring(0, 8)}...</p>
            </div>
        </div>
    `).join('');
}

// Update header statistics
function updateHeaderStats(servers) {
    const total = servers.length;
    const online = servers.filter(s => s.status === 'online').length;
    const offline = servers.filter(s => s.status === 'offline').length;

    document.getElementById('totalServers').textContent = total;
    document.getElementById('onlineServers').textContent = online;
    document.getElementById('offlineServers').textContent = offline;
}

// Load server details
async function loadServerDetails(serverId, hostname) {
    currentServer = serverId;

    document.getElementById('serverName').textContent = hostname;
    document.getElementById('serverDetails').style.display = 'block';

    // Scroll to details
    document.getElementById('serverDetails').scrollIntoView({ behavior: 'smooth' });

    // Load all metrics
    await loadLatestMetrics(serverId);
}

// Load latest metrics for a server
async function loadLatestMetrics(serverId) {
    try {
        const response = await fetch(`${API_URL}/metrics/server/${serverId}/latest`);
        const result = await response.json();

        if (result.success) {
            const data = result.data;

            // Display system metrics
            if (data.system) {
                displaySystemMetrics(data.system.data);
            }

            // Display network metrics
            if (data.network) {
                displayNetworkMetrics(data.network.data);
            }

            // Display MySQL metrics
            if (data.mysql) {
                displayMySQLMetrics(data.mysql.data);
            }

            // Display security metrics
            if (data.security) {
                displaySecurityMetrics(data.security.data);
            }

            // Display web server metrics
            if (data.webserver) {
                displayWebServerMetrics(data.webserver.data);
            }
        }
    } catch (error) {
        console.error('Error loading metrics:', error);
    }
}

// Display system metrics
function displaySystemMetrics(data) {
    // CPU Chart
    if (data.cpu) {
        const cpuData = {
            labels: ['Used', 'Free'],
            datasets: [{
                data: [data.cpu.cpu_percent_total, 100 - data.cpu.cpu_percent_total],
                backgroundColor: ['#e74c3c', '#ecf0f1']
            }]
        };

        createDoughnutChart('cpuChart', cpuData, `${data.cpu.cpu_percent_total.toFixed(1)}%`);
    }

    // Memory Chart
    if (data.memory) {
        const memoryData = {
            labels: ['Used', 'Free'],
            datasets: [{
                data: [data.memory.ram_percent, 100 - data.memory.ram_percent],
                backgroundColor: ['#3498db', '#ecf0f1']
            }]
        };

        createDoughnutChart('memoryChart', memoryData, `${data.memory.ram_percent.toFixed(1)}%`);
    }

    // Disk Info
    if (data.disk && data.disk.partitions) {
        const diskHtml = data.disk.partitions.map(partition => `
            <div class="info-row">
                <span class="info-label">${partition.mountpoint}</span>
                <span class="info-value">${partition.percent.toFixed(1)}% (${formatBytes(partition.used)} / ${formatBytes(partition.total)})</span>
            </div>
        `).join('');
        document.getElementById('diskInfo').innerHTML = diskHtml;
    }

    // System Info
    if (data.system_info) {
        const sysInfo = `
            <div class="info-row">
                <span class="info-label">Platform</span>
                <span class="info-value">${data.system_info.platform} ${data.system_info.platform_release}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Architecture</span>
                <span class="info-value">${data.system_info.architecture}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Processor</span>
                <span class="info-value">${data.system_info.processor}</span>
            </div>
        `;
        document.getElementById('systemInfo').innerHTML = sysInfo;
    }

    // Load Average Chart
    if (data.cpu) {
        const loadData = {
            labels: ['1 min', '5 min', '15 min'],
            datasets: [{
                label: 'Load Average',
                data: [data.cpu.load_average_1min, data.cpu.load_average_5min, data.cpu.load_average_15min],
                backgroundColor: '#3498db'
            }]
        };

        createBarChart('loadChart', loadData);
    }
}

// Display network metrics
function displayNetworkMetrics(data) {
    if (data.network_io && data.network_io.total) {
        const networkHtml = `
            <div class="info-row">
                <span class="info-label">Bytes Sent</span>
                <span class="info-value">${formatBytes(data.network_io.total.bytes_sent)}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Bytes Received</span>
                <span class="info-value">${formatBytes(data.network_io.total.bytes_recv)}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Packets Sent</span>
                <span class="info-value">${data.network_io.total.packets_sent.toLocaleString()}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Packets Received</span>
                <span class="info-value">${data.network_io.total.packets_recv.toLocaleString()}</span>
            </div>
        `;
        document.getElementById('networkInfo').innerHTML = networkHtml;
        document.getElementById('networkDetails').innerHTML = networkHtml;
    }

    if (data.connections && data.connections.connection_stats) {
        const connHtml = Object.entries(data.connections.connection_stats)
            .map(([state, count]) => `
                <div class="info-row">
                    <span class="info-label">${state}</span>
                    <span class="info-value">${count}</span>
                </div>
            `).join('');
        document.getElementById('connectionsInfo').innerHTML = connHtml;
    }
}

// Display MySQL metrics
function displayMySQLMetrics(data) {
    if (data.status && !data.status.error) {
        const mysqlHtml = `
            <div class="info-row">
                <span class="info-label">Connections</span>
                <span class="info-value">${data.status.connections}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Queries</span>
                <span class="info-value">${data.status.queries.toLocaleString()}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Slow Queries</span>
                <span class="info-value">${data.status.slow_queries}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Threads Running</span>
                <span class="info-value">${data.status.threads_running}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Uptime</span>
                <span class="info-value">${formatDuration(data.status.uptime)}</span>
            </div>
        `;
        document.getElementById('mysqlStatus').innerHTML = mysqlHtml;
    } else {
        document.getElementById('mysqlStatus').innerHTML = '<p>MySQL monitoring not available</p>';
    }

    if (data.slow_queries && data.slow_queries.slow_queries && data.slow_queries.slow_queries.length > 0) {
        const slowHtml = data.slow_queries.slow_queries.slice(0, 5).map(query => `
            <div class="event-item">
                <div><strong>Avg Time:</strong> ${query.avg_time?.toFixed(3)}s</div>
                <div><strong>Executions:</strong> ${query.exec_count}</div>
                <div class="event-message">${query.query?.substring(0, 100)}...</div>
            </div>
        `).join('');
        document.getElementById('slowQueries').innerHTML = slowHtml;
    } else {
        document.getElementById('slowQueries').innerHTML = '<p>No slow queries detected</p>';
    }
}

// Display security metrics
function displaySecurityMetrics(data) {
    if (data.recent_events && data.recent_events.length > 0) {
        const eventsHtml = data.recent_events.slice(0, 10).map(event => `
            <div class="event-item ${event.type === 'login_failed' ? 'warning' : ''}">
                <div class="event-time">${formatDate(event.timestamp)}</div>
                <div class="event-message">
                    <strong>${event.type}:</strong> ${event.user || 'N/A'} from ${event.ip || 'N/A'}
                </div>
            </div>
        `).join('');
        document.getElementById('securityEvents').innerHTML = eventsHtml;
    } else {
        document.getElementById('securityEvents').innerHTML = '<p>No recent security events</p>';
    }

    if (data.failed_login_summary) {
        const failedHtml = `
            <div class="info-row">
                <span class="info-label">Total Failed Attempts</span>
                <span class="info-value">${data.failed_login_summary.total_failed}</span>
            </div>
            <h4 style="margin-top: 15px;">By IP Address:</h4>
            ${Object.entries(data.failed_login_summary.by_ip || {}).slice(0, 5).map(([ip, count]) => `
                <div class="info-row">
                    <span class="info-label">${ip}</span>
                    <span class="info-value">${count} attempts</span>
                </div>
            `).join('')}
        `;
        document.getElementById('failedLogins').innerHTML = failedHtml;
    }
}

// Display web server metrics
function displayWebServerMetrics(data) {
    if (data.apache && !data.apache.error) {
        const apacheHtml = `
            <h4>Apache Status</h4>
            <div class="info-row">
                <span class="info-label">Busy Workers</span>
                <span class="info-value">${data.apache.busy_workers}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Idle Workers</span>
                <span class="info-value">${data.apache.idle_workers}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Requests/sec</span>
                <span class="info-value">${data.apache.requests_per_sec?.toFixed(2)}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Total Accesses</span>
                <span class="info-value">${data.apache.total_accesses?.toLocaleString()}</span>
            </div>
        `;
        document.getElementById('webserverStatus').innerHTML = apacheHtml;
    } else if (data.nginx && !data.nginx.error) {
        const nginxHtml = `
            <h4>Nginx Status</h4>
            <div class="info-row">
                <span class="info-label">Active Connections</span>
                <span class="info-value">${data.nginx.active_connections}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Reading</span>
                <span class="info-value">${data.nginx.reading}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Writing</span>
                <span class="info-value">${data.nginx.writing}</span>
            </div>
            <div class="info-row">
                <span class="info-label">Waiting</span>
                <span class="info-value">${data.nginx.waiting}</span>
            </div>
        `;
        document.getElementById('webserverStatus').innerHTML = nginxHtml;
    } else {
        document.getElementById('webserverStatus').innerHTML = '<p>Web server monitoring not available</p>';
    }
}

// Chart creation helpers
function createDoughnutChart(canvasId, data, centerText) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    // Destroy existing chart
    if (charts[canvasId]) {
        charts[canvasId].destroy();
    }

    charts[canvasId] = new Chart(ctx, {
        type: 'doughnut',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.label + ': ' + context.parsed.toFixed(1) + '%';
                        }
                    }
                }
            },
            cutout: '70%'
        },
        plugins: [{
            beforeDraw: function(chart) {
                const width = chart.width;
                const height = chart.height;
                const ctx = chart.ctx;
                ctx.restore();
                const fontSize = (height / 114).toFixed(2);
                ctx.font = fontSize + "em sans-serif";
                ctx.textBaseline = "middle";
                const text = centerText;
                const textX = Math.round((width - ctx.measureText(text).width) / 2);
                const textY = height / 2;
                ctx.fillText(text, textX, textY);
                ctx.save();
            }
        }]
    });
}

function createBarChart(canvasId, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    if (charts[canvasId]) {
        charts[canvasId].destroy();
    }

    charts[canvasId] = new Chart(ctx, {
        type: 'bar',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

// Tab switching
function showTab(tabName) {
    // Hide all tab contents
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });

    // Remove active class from all buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });

    // Show selected tab
    document.getElementById('tab-' + tabName).classList.add('active');

    // Add active class to clicked button
    event.target.classList.add('active');
}

// Close details
function closeDetails() {
    document.getElementById('serverDetails').style.display = 'none';
    currentServer = null;
}

// Auto refresh
function startAutoRefresh() {
    refreshInterval = setInterval(() => {
        loadServers();
        if (currentServer) {
            loadLatestMetrics(currentServer);
        }
    }, 30000); // Refresh every 30 seconds
}

// Utility functions
function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString();
}

function formatDuration(seconds) {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);

    if (days > 0) {
        return `${days}d ${hours}h ${minutes}m`;
    } else if (hours > 0) {
        return `${hours}h ${minutes}m`;
    } else {
        return `${minutes}m`;
    }
}
