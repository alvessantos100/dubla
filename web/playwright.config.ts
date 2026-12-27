import { defineConfig } from '@playwright/test'

const baseURL = 'http://127.0.0.1:18731'

export default defineConfig({
  testDir: './tests',
  forbidOnly: !!process.env.CI,
  workers: 1,
  use: { baseURL, viewport: { width: 1280, height: 850 }, locale: 'pt-BR' },
  webServer: {
    command: 'cd .. && python -m uvicorn server.app:app --host 127.0.0.1 --port 18731',
    url: baseURL + '/api/status',
    reuseExistingServer: false,
    env: {
      DUBLA_DATA: 'web/.cache/e2e/data',
      XDG_CONFIG_HOME: 'web/.cache/e2e/config',
      GOOGLE_TTS_API_KEY: '',
    },
  },
})
