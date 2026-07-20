import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  retries: 0,
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:8765',
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'desktop-chrome', use: { ...devices['Desktop Chrome'], channel: 'chrome' } },
    { name: 'mobile-chrome', use: { ...devices['Pixel 7'], channel: 'chrome' } },
  ],
  webServer: {
    command: 'powershell -NoProfile -ExecutionPolicy Bypass -File ..\\scripts\\run-e2e-server.ps1',
    url: 'http://127.0.0.1:8765/api/health',
    reuseExistingServer: true,
    timeout: 120000,
  },
})
