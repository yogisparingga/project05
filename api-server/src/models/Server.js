const mongoose = require('mongoose');

const serverSchema = new mongoose.Schema({
  server_id: {
    type: String,
    required: true,
    unique: true,
    index: true
  },
  hostname: {
    type: String,
    required: true
  },
  first_seen: {
    type: Date,
    default: Date.now
  },
  last_seen: {
    type: Date,
    default: Date.now
  },
  status: {
    type: String,
    enum: ['online', 'offline', 'warning'],
    default: 'online'
  },
  system_info: {
    platform: String,
    platform_release: String,
    platform_version: String,
    architecture: String,
    processor: String
  },
  metadata: {
    type: Map,
    of: mongoose.Schema.Types.Mixed
  }
}, {
  timestamps: true
});

// Index for querying
serverSchema.index({ last_seen: -1 });
serverSchema.index({ status: 1 });

module.exports = mongoose.model('Server', serverSchema);
