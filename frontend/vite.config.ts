import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'

import vercel from './vercel.json'

// The preview server sends the production security headers, so tests run with them.
const headers = Object.fromEntries(vercel.headers[0]!.headers.map((h) => [h.key, h.value]))

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, import.meta.dirname, '')
  // The browser only talks to this origin, so the session cookie is first-party.
  const proxy = { '/api': { target: env.BACKEND_URL || 'http://127.0.0.1:8000' } }
  return {
    plugins: [react(), tailwindcss()],
    server: { port: 5173, strictPort: true, proxy },
    preview: { port: 4173, strictPort: true, proxy, headers },
    test: {
      environment: 'jsdom',
      environmentOptions: { jsdom: { url: 'http://localhost:5173' } },
      include: ['src/**/*.test.{ts,tsx}'],
      testTimeout: 20_000,
      setupFiles: ['src/test/setup.ts'],
    },
  }
})
