const mongoose = require('mongoose');

const alertSchema = new mongoose.Schema({
  server_id: {
    type: String,
    required: true,
    index: true
  },
  hostname: {
    type: String,
    required: true
  },
  alert_type: {
    type: String,
    required: true,
    enum: ['cpu', 'memory', 'disk', 'network', 'security', 'mysql', 'webserver', 'custom']
  },
  severity: {
    type: String,
    required: true,
    enum: ['info', 'warning', 'critical'],
    default: 'info'
  },
  title: {
    type: String,
    required: true
  },
  message: {
    type: String,
    required: true
  },
  value: {
    type: mongoose.Schema.Types.Mixed
  },
  threshold: {
    type: Number
  },
  resolved: {
    type: Boolean,
    default: false
  },
  resolved_at: {
    type: Date
  },
  metadata: {
    type: Map,
    of: mongoose.Schema.Types.Mixed
  }
}, {
  timestamps: true
});

// Indexes
alertSchema.index({ server_id: 1, resolved: 1, createdAt: -1 });
alertSchema.index({ severity: 1, resolved: 1 });
alertSchema.index({ createdAt: -1 });

module.exports = mongoose.model('Alert', alertSchema);
