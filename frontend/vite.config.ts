import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    headers: {
      'Cross-Origin-Opener-Policy': 'same-origin-allow-popups',
    },
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        secure: false,
        configure: (proxy) => {
          proxy.on('error', (err, _req, res) => {
            // Guard: only write if headers have not already been sent
            if ('headersSent' in res && res.headersSent) return;
            if ('writeHead' in res) {
              try {
                res.writeHead(502, { 'Content-Type': 'application/json' });
                res.end(JSON.stringify({ detail: 'Backend unavailable. Ensure the Python server is running on port 8000.' }));
              } catch (_) {
                // Response already closed — ignore
              }
            }
          });
        }
      }
    }
  }
});
