const express = require('express');
const router = express.Router();

const metricsRoutes = require('./metrics');
const serversRoutes = require('./servers');
const alertsRoutes = require('./alerts');

// Mount routes
router.use('/metrics', metricsRoutes);
router.use('/servers', serversRoutes);
router.use('/alerts', alertsRoutes);

// API info endpoint
router.get('/', (req, res) => {
  res.json({
    name: 'Server Monitoring API',
    version: '1.0.0',
    endpoints: {
      metrics: '/api/metrics',
      servers: '/api/servers',
      alerts: '/api/alerts',
      health: '/health'
    }
  });
});

module.exports = router;
