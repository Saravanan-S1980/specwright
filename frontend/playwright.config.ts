import { defineConfig } from "@playwright/test";

// The browser tests click through the real web app, which talks to the real Specwright API.
// Only the models are scripted: backend/app/demo/scripted_server.py answers from saved eval runs.
const API_PORT = 8765;
const WEB_PORT = 3100;
const API_URL = `http://127.0.0.1:${API_PORT}`;

export default defineConfig({
  testDir: "./e2e",
  testIgnore: /demo\.spec\.ts/, // the public demo has its own server and config (playwright.demo.config.ts)
  // One worker: every test shares one scripted server and one database, and the main path builds on itself.
  workers: 1,
  fullyParallel: false,
  timeout: 120_000,
  expect: { timeout: 20_000 },
  reporter: [["list"]],
  use: { baseURL: `http://127.0.0.1:${WEB_PORT}`, viewport: { width: 1280, height: 900 }, trace: "off" },
  webServer: [
    {
      command: `python -m app.demo.scripted_server --port ${API_PORT}`,
      cwd: "../backend",
      env: { SPECWRIGHT_TEST_ONLY_SCRIPTED_MODELS: "1" },
      url: `${API_URL}/health`,
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      // The API address is read when the app is built (next.config.ts), so it is set for the build too.
      command: `npm run build && npm run start -- -H 127.0.0.1 -p ${WEB_PORT}`,
      env: { SPECWRIGHT_API_URL: API_URL },
      url: `http://127.0.0.1:${WEB_PORT}`,
      reuseExistingServer: false,
      timeout: 240_000,
    },
  ],
});
