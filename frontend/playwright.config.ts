import { defineConfig, devices } from '@playwright/test';

/**
 * E2E против собранного стека: docker compose up --build (http://localhost:8080).
 * Админские сценарии требуют ADMIN_EMAIL/ADMIN_PASSWORD из .env
 * (переменные E2E_ADMIN_EMAIL / E2E_ADMIN_PASSWORD).
 */
export default defineConfig({
  testDir: './e2e',
  timeout: 45_000,
  fullyParallel: false,
  retries: 1,
  reporter: [['list']],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:8080',
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
      testIgnore: /mobile\.spec\.ts/,
    },
    { name: 'mobile', use: { ...devices['Pixel 7'] }, testMatch: /mobile\.spec\.ts/ },
  ],
});
