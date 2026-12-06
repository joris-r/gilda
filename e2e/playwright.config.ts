import { defineConfig, devices } from '@playwright/test'

const PORT = 8001
const WEBKIT_PORT = 13333
const DATABASE_URL =
  process.env.DATABASE_URL ?? 'postgresql+asyncpg://gilda:gilda@localhost:15432/gilda_test'

export default defineConfig({
  testDir: './tests',
  reporter: [['list'], ['./slowest-reporter.ts']],
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    actionTimeout: 5_000,
  },
  // `make test-e2e-browsers` runs the whole suite on Firefox and WebKit; WebKit runs in the
  // `playwright-webkit` service of compose.yaml.
  projects: process.env.E2E_OTHER_BROWSERS
    ? [
        { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
        {
          name: 'webkit',
          use: {
            ...devices['Desktop Safari'],
            connectOptions: { wsEndpoint: `ws://127.0.0.1:${WEBKIT_PORT}/` },
          },
        },
      ]
    : [
        {
          name: 'chromium',
          use: { ...devices['Desktop Chrome'] },
          testIgnore: /\.firefox\.spec\.ts$/,
        },
        {
          name: 'firefox',
          use: { ...devices['Desktop Firefox'] },
          testMatch: /\.firefox\.spec\.ts$/,
        },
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
