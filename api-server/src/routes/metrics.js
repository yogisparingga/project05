const express = require('express');
const router = express.Router();
const { authMiddleware } = require('../middleware/auth');
const metricsController = require('../controllers/metricsController');

// Submit metrics (from agents)
router.post('/', authMiddleware, metricsController.submitMetrics);

// Get metrics by server
router.get('/server/:serverId', metricsController.getMetricsByServer);

// Get metrics by type
router.get('/server/:serverId/:metricsType', metricsController.getMetricsByType);

// Get latest metrics
router.get('/server/:serverId/latest', metricsController.getLatestMetrics);

// Get aggregated metrics
router.get('/server/:serverId/aggregate/:metricsType', metricsController.getAggregatedMetrics);

// Delete old metrics
router.delete('/cleanup', authMiddleware, metricsController.cleanupOldMetrics);

module.exports = router;
