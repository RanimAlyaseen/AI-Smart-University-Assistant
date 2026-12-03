/// <reference types="vitest/config" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Before the backend exists, run the contract mock from docs/architecture:
//   python tools/mock_server.py openapi/openapi.yaml 4010
// Later, set VITE_API_TARGET=http://127.0.0.1:8000 to point at Ahmad's FastAPI.
export default defineConfig({
  plugins: [react()],
  test: { include: ['src/**/*.test.{ts,tsx}'], environment: 'node' },
  server: {
    port: 5173,
    proxy: { '/api': { target: process.env.VITE_API_TARGET ?? 'http://127.0.0.1:4010', changeOrigin: false } },
  },
});
