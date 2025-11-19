const express = require('express');
const router = express.Router();
const serversController = require('../controllers/serversController');

// Get all servers
router.get('/', serversController.getAllServers);

// Get server by ID
router.get('/:serverId', serversController.getServerById);

// Get server statistics
router.get('/:serverId/stats', serversController.getServerStats);

// Update server status
router.put('/:serverId/status', serversController.updateServerStatus);

module.exports = router;
