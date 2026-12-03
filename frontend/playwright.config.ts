import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  timeout: 30_000,
  use: { baseURL: 'http://127.0.0.1:5173', trace: 'retain-on-failure' },
  projects: [{
    name: 'chromium',
    use: {
      ...devices['Desktop Chrome'],
      permissions: ['microphone'],
      launchOptions: { args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] },
    },
  }],
  webServer: [
    {
      command: '../.venv/bin/uvicorn stt.main:app --host 127.0.0.1 --port 8010',
      env: { INFERENCE_BACKEND: 'mock', MODEL_LOAD_ON_STARTUP: 'true' },
      url: 'http://127.0.0.1:8010/health/ready',
      reuseExistingServer: true,
    },
    {
      command: 'npm run dev -- --host 127.0.0.1',
      url: 'http://127.0.0.1:5173',
      reuseExistingServer: true,
    },
  ],
})
