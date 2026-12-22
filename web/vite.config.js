import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The browser talks only to the local backend. The dev proxy keeps requests
// same-origin, so no CORS setup and no key in the browser are needed.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/chat': 'http://127.0.0.1:8000',
      '/approve': 'http://127.0.0.1:8000',
      '/tickets': 'http://127.0.0.1:8000',
      '/refunds': 'http://127.0.0.1:8000',
      '/logs': 'http://127.0.0.1:8000',
    },
  },
})
