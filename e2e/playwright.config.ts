import { defineConfig, devices } from '@playwright/test'

const PORT = 8001
const DATABASE_URL =
  process.env.DATABASE_URL ?? 'postgresql+asyncpg://gilda:gilda@localhost:15432/gilda_test'

export default defineConfig({
  testDir: './tests',
  reporter: [['list'], ['./slowest-reporter.ts']],
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    actionTimeout: 5_000,
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] }, testIgnore: /\.firefox\.spec\.ts$/ },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] }, testMatch: /\.firefox\.spec\.ts$/ },
  ],
  webServer: {
    command:
      'uv run --directory ../backend litestar --app gilda.app:create_app database upgrade --no-prompt && ' +
      `uv run --directory ../backend litestar --app tests.e2e_app:create_app run --port ${PORT}`,
    port: PORT,
    env: {
      DATABASE_URL,
      FRONTEND_URL: `http://127.0.0.1:${PORT}`,
    },
    reuseExistingServer: false,
    timeout: 120_000,
  },
})
