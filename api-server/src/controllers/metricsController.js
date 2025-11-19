const Metric = require('../models/Metric');
const Server = require('../models/Server');

class MetricsController {
  // Submit metrics from monitoring agents
  async submitMetrics(req, res) {
    try {
      const { server_id, hostname, metrics_type, timestamp, data } = req.body;

      // Validate required fields
      if (!server_id || !hostname || !metrics_type || !data) {
        return res.status(400).json({
          error: 'Bad Request',
          message: 'Missing required fields: server_id, hostname, metrics_type, data'
        });
      }

      // Update or create server record
      await Server.findOneAndUpdate(
        { server_id },
        {
          server_id,
          hostname,
          last_seen: new Date(),
          status: 'online',
          $setOnInsert: {
            first_seen: new Date()
          },
          ...(data.system_info && { system_info: data.system_info })
        },
        { upsert: true, new: true }
      );

      // Create metric record
      const metric = new Metric({
        server_id,
        hostname,
        metrics_type,
        timestamp: timestamp || new Date(),
        data
      });

      await metric.save();

      res.status(201).json({
        success: true,
        message: 'Metrics submitted successfully',
        metric_id: metric._id
      });
    } catch (error) {
      console.error('Error submitting metrics:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Get metrics by server
  async getMetricsByServer(req, res) {
    try {
      const { serverId } = req.params;
      const { limit = 100, skip = 0, startDate, endDate } = req.query;

      const query = { server_id: serverId };

      // Add date range filter if provided
      if (startDate || endDate) {
        query.timestamp = {};
        if (startDate) query.timestamp.$gte = new Date(startDate);
        if (endDate) query.timestamp.$lte = new Date(endDate);
      }

      const metrics = await Metric.find(query)
        .sort({ timestamp: -1 })
        .limit(parseInt(limit))
        .skip(parseInt(skip))
        .lean();

      const total = await Metric.countDocuments(query);

      res.json({
        success: true,
        data: metrics,
        pagination: {
          total,
          limit: parseInt(limit),
          skip: parseInt(skip),
          hasMore: total > (parseInt(skip) + parseInt(limit))
        }
      });
    } catch (error) {
      console.error('Error getting metrics:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Get metrics by type
  async getMetricsByType(req, res) {
    try {
      const { serverId, metricsType } = req.params;
      const { limit = 100, skip = 0, startDate, endDate } = req.query;

      const query = {
        server_id: serverId,
        metrics_type: metricsType
      };

      // Add date range filter
      if (startDate || endDate) {
        query.timestamp = {};
        if (startDate) query.timestamp.$gte = new Date(startDate);
        if (endDate) query.timestamp.$lte = new Date(endDate);
      }

      const metrics = await Metric.find(query)
        .sort({ timestamp: -1 })
        .limit(parseInt(limit))
        .skip(parseInt(skip))
        .lean();

      const total = await Metric.countDocuments(query);

      res.json({
        success: true,
        data: metrics,
        pagination: {
          total,
          limit: parseInt(limit),
          skip: parseInt(skip),
          hasMore: total > (parseInt(skip) + parseInt(limit))
        }
      });
    } catch (error) {
      console.error('Error getting metrics by type:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Get latest metrics for all types
  async getLatestMetrics(req, res) {
    try {
      const { serverId } = req.params;

      const metricsTypes = ['system', 'network', 'mysql', 'files', 'security', 'webserver'];
      const latestMetrics = {};

      for (const type of metricsTypes) {
        const metric = await Metric.findOne({
          server_id: serverId,
          metrics_type: type
        })
          .sort({ timestamp: -1 })
          .lean();

        if (metric) {
          latestMetrics[type] = metric;
        }
      }

      res.json({
        success: true,
        server_id: serverId,
        data: latestMetrics
      });
    } catch (error) {
      console.error('Error getting latest metrics:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Get aggregated metrics (hourly/daily averages)
  async getAggregatedMetrics(req, res) {
    try {
      const { serverId, metricsType } = req.params;
      const { interval = 'hour', limit = 24 } = req.query;

      // Calculate time grouping based on interval
      let groupFormat;
      switch (interval) {
        case 'minute':
          groupFormat = '%Y-%m-%d %H:%M';
          break;
        case 'hour':
          groupFormat = '%Y-%m-%d %H:00';
          break;
        case 'day':
          groupFormat = '%Y-%m-%d';
          break;
        default:
          groupFormat = '%Y-%m-%d %H:00';
      }

      const aggregated = await Metric.aggregate([
        {
          $match: {
            server_id: serverId,
            metrics_type: metricsType
          }
        },
        {
          $sort: { timestamp: -1 }
        },
        {
          $limit: parseInt(limit) * 10 // Get more data points for aggregation
        },
        {
          $group: {
            _id: {
              $dateToString: { format: groupFormat, date: '$timestamp' }
            },
            count: { $sum: 1 },
            timestamp: { $first: '$timestamp' },
            data: { $first: '$data' }
          }
        },
        {
          $sort: { timestamp: -1 }
        },
        {
          $limit: parseInt(limit)
        }
      ]);

      res.json({
        success: true,
        server_id: serverId,
        metrics_type: metricsType,
        interval,
        data: aggregated
      });
    } catch (error) {
      console.error('Error getting aggregated metrics:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Cleanup old metrics
  async cleanupOldMetrics(req, res) {
    try {
      const { days = 30 } = req.query;
      const cutoffDate = new Date();
      cutoffDate.setDate(cutoffDate.getDate() - parseInt(days));

      const result = await Metric.deleteMany({
        timestamp: { $lt: cutoffDate }
      });

      res.json({
        success: true,
        message: `Deleted ${result.deletedCount} old metric records`,
        deleted_count: result.deletedCount,
        cutoff_date: cutoffDate
      });
    } catch (error) {
      console.error('Error cleaning up metrics:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }
}

module.exports = new MetricsController();
