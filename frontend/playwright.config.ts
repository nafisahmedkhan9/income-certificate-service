import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { defineConfig } from '@playwright/test'

// Each run uses its own temporary database, never the development data.
process.env.E2E_DATA_DIR ??= mkdtempSync(join(tmpdir(), 'sevasetu-e2e-'))

const BACKEND = 'http://127.0.0.1:8010'
const python =
  process.env.E2E_PYTHON ??
  (process.platform === 'win32' ? '.venv\\Scripts\\python.exe' : '.venv/bin/python')

export default defineConfig({
  testDir: 'e2e',
  fullyParallel: true,
  workers: 2, // each worker runs its own browser
  timeout: 90_000,
  expect: { timeout: 15_000 },
  reporter: 'list',
  use: {
    baseURL: 'http://localhost:4173',
    // Uses the installed Chrome. Set E2E_CHANNEL=chromium after "npx playwright install chromium".
    channel: process.env.E2E_CHANNEL ?? 'chrome',
    viewport: { width: 1366, height: 820 },
  },
  webServer: [
    {
      command: `${python} -m uvicorn app.main:app --port 8010`,
      cwd: '../backend',
      url: `${BACKEND}/api/health`,
      env: {
        DATA_DIR: process.env.E2E_DATA_DIR,
        JWT_SECRET: 'e2e-only-secret-'.repeat(3),
        ENVIRONMENT: 'production',
        ALLOWED_ORIGINS: 'http://localhost:4173',
        SEED_DEMO_DATA: 'true',
        GROQ_API_KEY: '', // tests use the rule-based checks and never call the provider
      },
    },
    {
      command: 'npm run build && npm run preview',
      url: 'http://localhost:4173',
      env: { BACKEND_URL: BACKEND },
      timeout: 90_000,
    },
  ],
})
