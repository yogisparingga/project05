const mongoose = require('mongoose');

const metricSchema = new mongoose.Schema({
  server_id: {
    type: String,
    required: true,
    index: true
  },
  hostname: {
    type: String,
    required: true
  },
  metrics_type: {
    type: String,
    required: true,
    enum: ['system', 'network', 'mysql', 'files', 'security', 'webserver'],
    index: true
  },
  timestamp: {
    type: Date,
    required: true,
    index: true
  },
  data: {
    type: mongoose.Schema.Types.Mixed,
    required: true
  }
}, {
  timestamps: true
});

// Compound indexes for efficient querying
metricSchema.index({ server_id: 1, metrics_type: 1, timestamp: -1 });
metricSchema.index({ timestamp: -1 });

// TTL index to automatically delete old metrics after 30 days
metricSchema.index({ timestamp: 1 }, { expireAfterSeconds: 30 * 24 * 60 * 60 });

module.exports = mongoose.model('Metric', metricSchema);
