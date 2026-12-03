import { defineConfig } from '@playwright/test';

// The end-to-end journeys (T-13.15). `npm run e2e` starts a fake of the service (tests/e2e/support/fake-agent-server.mjs, which
// answers with the recordings of the real service) and the web project against it, and drives a browser. No real model, no
// real service. The browser is the Google Chrome that is installed (E2E_BROWSER_CHANNEL changes it: `msedge`, or empty to use
// a Chromium that Playwright downloaded). They are not part of `npm run check`.
const webPort = process.env.E2E_WEB_PORT ?? '9017';
const agentPort = process.env.FAKE_AGENT_PORT ?? '7997';
const channel = process.env.E2E_BROWSER_CHANNEL ?? 'chrome';
const token = 'e2e-admin-token';
// `npm run e2e` runs from the project folder.
const projectRoot = process.cwd();

export default defineConfig({
  testDir: '../tests/e2e',
  outputDir: '../reports/test-results',
  testMatch: '**/*.spec.ts',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  // The first request of each route waits for the dev server to compile it.
  timeout: 180_000,
  expect: { timeout: 60_000 },
  reporter: [['list'], ['html', { open: 'never', outputFolder: '../reports/playwright' }]],
  use: {
    baseURL: `http://127.0.0.1:${webPort}`,
    channel: channel.length > 0 ? channel : undefined,
    headless: true,
    // A trace records request bodies and headers: off unless asked for.
    trace: process.env.E2E_TRACE === 'true' ? 'retain-on-failure' : 'off',
    screenshot: 'only-on-failure',
  },
  webServer: [
    {
      command: 'node tests/e2e/support/fake-agent-server.mjs',
      cwd: projectRoot,
      url: `http://127.0.0.1:${agentPort}/health`,
      reuseExistingServer: true,
      timeout: 30_000,
      env: { FAKE_AGENT_PORT: agentPort, FAKE_AGENT_TOKEN: token },
    },
    {
      command: 'node scripts/dev.mjs',
      cwd: projectRoot,
      url: `http://127.0.0.1:${webPort}/api/v1/switches`,
      reuseExistingServer: true,
      timeout: 240_000,
      env: { WEB_UI_PORT: webPort, AI_AGENT_BASE_URL: `http://127.0.0.1:${agentPort}`, AI_AGENT_ADMIN_TOKEN: token, NODE_ENV: 'development' },
    },
  ],
});
