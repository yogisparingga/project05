const Server = require('../models/Server');
const Metric = require('../models/Metric');

class ServersController {
  // Get all servers
  async getAllServers(req, res) {
    try {
      const { status, sortBy = 'last_seen', order = 'desc' } = req.query;

      const query = {};
      if (status) {
        query.status = status;
      }

      const servers = await Server.find(query)
        .sort({ [sortBy]: order === 'desc' ? -1 : 1 })
        .lean();

      // Mark servers as offline if not seen recently
      const now = new Date();
      const offlineThreshold = 5 * 60 * 1000; // 5 minutes

      servers.forEach(server => {
        const timeSinceLastSeen = now - new Date(server.last_seen);
        if (timeSinceLastSeen > offlineThreshold) {
          server.status = 'offline';
        }
      });

      res.json({
        success: true,
        count: servers.length,
        data: servers
      });
    } catch (error) {
      console.error('Error getting servers:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Get server by ID
  async getServerById(req, res) {
    try {
      const { serverId } = req.params;

      const server = await Server.findOne({ server_id: serverId }).lean();

      if (!server) {
        return res.status(404).json({
          error: 'Not Found',
          message: 'Server not found'
        });
      }

      // Check if server is offline
      const now = new Date();
      const timeSinceLastSeen = now - new Date(server.last_seen);
      const offlineThreshold = 5 * 60 * 1000; // 5 minutes

      if (timeSinceLastSeen > offlineThreshold) {
        server.status = 'offline';
      }

      res.json({
        success: true,
        data: server
      });
    } catch (error) {
      console.error('Error getting server:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Get server statistics
  async getServerStats(req, res) {
    try {
      const { serverId } = req.params;

      const server = await Server.findOne({ server_id: serverId });

      if (!server) {
        return res.status(404).json({
          error: 'Not Found',
          message: 'Server not found'
        });
      }

      // Get metrics count by type
      const metricsCount = await Metric.aggregate([
        { $match: { server_id: serverId } },
        { $group: { _id: '$metrics_type', count: { $sum: 1 } } }
      ]);

      // Get latest metric timestamp for each type
      const latestMetrics = await Metric.aggregate([
        { $match: { server_id: serverId } },
        { $sort: { timestamp: -1 } },
        {
          $group: {
            _id: '$metrics_type',
            latest_timestamp: { $first: '$timestamp' }
          }
        }
      ]);

      // Calculate uptime
      const uptime = new Date() - new Date(server.first_seen);
      const uptimeDays = Math.floor(uptime / (1000 * 60 * 60 * 24));
      const uptimeHours = Math.floor((uptime % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));

      res.json({
        success: true,
        server_id: serverId,
        stats: {
          uptime_days: uptimeDays,
          uptime_hours: uptimeHours,
          metrics_count: metricsCount,
          latest_metrics: latestMetrics,
          first_seen: server.first_seen,
          last_seen: server.last_seen
        }
      });
    } catch (error) {
      console.error('Error getting server stats:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Update server status
  async updateServerStatus(req, res) {
    try {
      const { serverId } = req.params;
      const { status } = req.body;

      if (!['online', 'offline', 'warning'].includes(status)) {
        return res.status(400).json({
          error: 'Bad Request',
          message: 'Invalid status. Must be one of: online, offline, warning'
        });
      }

      const server = await Server.findOneAndUpdate(
        { server_id: serverId },
        { status },
        { new: true }
      );

      if (!server) {
        return res.status(404).json({
          error: 'Not Found',
          message: 'Server not found'
        });
      }

      res.json({
        success: true,
        message: 'Server status updated',
        data: server
      });
    } catch (error) {
      console.error('Error updating server status:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }
}

module.exports = new ServersController();
