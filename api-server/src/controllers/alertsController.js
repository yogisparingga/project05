const Alert = require('../models/Alert');

class AlertsController {
  // Get all alerts
  async getAllAlerts(req, res) {
    try {
      const {
        severity,
        resolved,
        limit = 50,
        skip = 0,
        sortBy = 'createdAt',
        order = 'desc'
      } = req.query;

      const query = {};

      if (severity) {
        query.severity = severity;
      }

      if (resolved !== undefined) {
        query.resolved = resolved === 'true';
      }

      const alerts = await Alert.find(query)
        .sort({ [sortBy]: order === 'desc' ? -1 : 1 })
        .limit(parseInt(limit))
        .skip(parseInt(skip))
        .lean();

      const total = await Alert.countDocuments(query);

      res.json({
        success: true,
        data: alerts,
        pagination: {
          total,
          limit: parseInt(limit),
          skip: parseInt(skip),
          hasMore: total > (parseInt(skip) + parseInt(limit))
        }
      });
    } catch (error) {
      console.error('Error getting alerts:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Get alerts by server
  async getAlertsByServer(req, res) {
    try {
      const { serverId } = req.params;
      const { resolved, limit = 50, skip = 0 } = req.query;

      const query = { server_id: serverId };

      if (resolved !== undefined) {
        query.resolved = resolved === 'true';
      }

      const alerts = await Alert.find(query)
        .sort({ createdAt: -1 })
        .limit(parseInt(limit))
        .skip(parseInt(skip))
        .lean();

      const total = await Alert.countDocuments(query);

      // Get alert counts by severity
      const severityCounts = await Alert.aggregate([
        { $match: { server_id: serverId, resolved: false } },
        { $group: { _id: '$severity', count: { $sum: 1 } } }
      ]);

      res.json({
        success: true,
        server_id: serverId,
        data: alerts,
        severity_counts: severityCounts,
        pagination: {
          total,
          limit: parseInt(limit),
          skip: parseInt(skip),
          hasMore: total > (parseInt(skip) + parseInt(limit))
        }
      });
    } catch (error) {
      console.error('Error getting server alerts:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Create alert
  async createAlert(req, res) {
    try {
      const {
        server_id,
        hostname,
        alert_type,
        severity,
        title,
        message,
        value,
        threshold,
        metadata
      } = req.body;

      // Validate required fields
      if (!server_id || !hostname || !alert_type || !severity || !title || !message) {
        return res.status(400).json({
          error: 'Bad Request',
          message: 'Missing required fields'
        });
      }

      const alert = new Alert({
        server_id,
        hostname,
        alert_type,
        severity,
        title,
        message,
        value,
        threshold,
        metadata
      });

      await alert.save();

      res.status(201).json({
        success: true,
        message: 'Alert created successfully',
        data: alert
      });
    } catch (error) {
      console.error('Error creating alert:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Resolve alert
  async resolveAlert(req, res) {
    try {
      const { alertId } = req.params;

      const alert = await Alert.findByIdAndUpdate(
        alertId,
        {
          resolved: true,
          resolved_at: new Date()
        },
        { new: true }
      );

      if (!alert) {
        return res.status(404).json({
          error: 'Not Found',
          message: 'Alert not found'
        });
      }

      res.json({
        success: true,
        message: 'Alert resolved successfully',
        data: alert
      });
    } catch (error) {
      console.error('Error resolving alert:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }

  // Delete alert
  async deleteAlert(req, res) {
    try {
      const { alertId } = req.params;

      const alert = await Alert.findByIdAndDelete(alertId);

      if (!alert) {
        return res.status(404).json({
          error: 'Not Found',
          message: 'Alert not found'
        });
      }

      res.json({
        success: true,
        message: 'Alert deleted successfully'
      });
    } catch (error) {
      console.error('Error deleting alert:', error);
      res.status(500).json({
        error: 'Internal Server Error',
        message: error.message
      });
    }
  }
}

module.exports = new AlertsController();
