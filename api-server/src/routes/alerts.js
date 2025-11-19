const express = require('express');
const router = express.Router();
const alertsController = require('../controllers/alertsController');

// Get all alerts
router.get('/', alertsController.getAllAlerts);

// Get alerts by server
router.get('/server/:serverId', alertsController.getAlertsByServer);

// Create alert
router.post('/', alertsController.createAlert);

// Resolve alert
router.put('/:alertId/resolve', alertsController.resolveAlert);

// Delete alert
router.delete('/:alertId', alertsController.deleteAlert);

module.exports = router;
