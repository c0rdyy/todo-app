import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// Бэкенд при разработке слушает 8000 порт. Прокси делает фронтенд и API
// одним источником, как в продакшене, поэтому cookie сессии работает без CORS.
const apiTarget = process.env.VITE_API_TARGET ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': { target: apiTarget, changeOrigin: false },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: true,
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    css: { modules: { classNameStrategy: 'non-scoped' } },
    restoreMocks: true,
  },
})
