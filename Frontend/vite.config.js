/* global process */
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// The API is reached through this dev server (/api → Django) so the app and
// the API share one origin; the httpOnly refresh-token cookie is SameSite=Strict
// and only works same-site. In production serve both from one domain as well.
const API_TARGET = process.env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    allowedHosts: ['.trycloudflare.com'],
    proxy: {
      '/api': { target: API_TARGET, changeOrigin: true },
    },
  },
})
