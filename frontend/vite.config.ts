import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/guide': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/docs': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/redoc': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/swagger': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/openapi.json': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/static': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      }
    }
  }
})
