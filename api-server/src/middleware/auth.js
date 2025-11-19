const authMiddleware = (req, res, next) => {
  const apiKey = process.env.API_KEY;

  // Skip auth if no API key is configured
  if (!apiKey || apiKey === 'your-secret-api-key-here') {
    return next();
  }

  // Get token from header
  const authHeader = req.headers.authorization;

  if (!authHeader) {
    return res.status(401).json({
      error: 'Unauthorized',
      message: 'No authorization header provided'
    });
  }

  // Check Bearer token format
  const parts = authHeader.split(' ');
  if (parts.length !== 2 || parts[0] !== 'Bearer') {
    return res.status(401).json({
      error: 'Unauthorized',
      message: 'Invalid authorization header format. Use: Bearer <token>'
    });
  }

  const token = parts[1];

  // Verify API key
  if (token !== apiKey) {
    return res.status(401).json({
      error: 'Unauthorized',
      message: 'Invalid API key'
    });
  }

  next();
};

module.exports = { authMiddleware };
