const { getDefaultConfig } = require('expo/metro-config');
const http = require('http');

const config = getDefaultConfig(__dirname);

const API_PORT = Number(process.env.API_PORT || 5055);

// On web the app calls /api/* on its own origin; forward it to the local Spring Boot API.
config.server = {
  ...config.server,
  enhanceMiddleware: (middleware) => (req, res, next) => {
    if (!req.url || !req.url.startsWith('/api')) return middleware(req, res, next);
    const proxy = http.request(
      { host: '127.0.0.1', port: API_PORT, path: req.url, method: req.method, headers: req.headers },
      (upstream) => {
        res.writeHead(upstream.statusCode || 502, upstream.headers);
        upstream.pipe(res);
      }
    );
    proxy.on('error', () => {
      res.writeHead(502, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ error: 'api_offline', message: 'Servidor local indisponível. Inicie com: npm run api' }));
    });
    req.pipe(proxy);
  },
};

module.exports = config;
