import { defineConfig } from "@playwright/test";

// The public demo, in a browser (e2e/demo.spec.ts). Like playwright.config.ts, no model is ever called: the API answers from saved
// eval runs. It is also read only, and it refuses to start if a key is set, so the keys are blanked here.
const API_PORT = 8770;
const WEB_PORT = 3200;
const API_URL = `http://127.0.0.1:${API_PORT}`;

export default defineConfig({
  testDir: "./e2e",
  testMatch: /demo\.spec\.ts/,
  workers: 1,
  timeout: 90_000,
  expect: { timeout: 20_000 },
  reporter: [["list"]],
  use: { baseURL: `http://127.0.0.1:${WEB_PORT}`, viewport: { width: 1280, height: 900 }, trace: "off" },
  webServer: [
    {
      command: "python -m app.demo.server",
      cwd: "../backend",
      env: { SPECWRIGHT_PUBLIC_DEMO: "1", PORT: String(API_PORT), SPECWRIGHT_API_KEY: "", ANTHROPIC_API_KEY: "", VOYAGE_API_KEY: "" },
      url: `${API_URL}/health`,
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: `npm run build && npm run start -- -H 127.0.0.1 -p ${WEB_PORT}`,
      env: { SPECWRIGHT_API_URL: API_URL },
      url: `http://127.0.0.1:${WEB_PORT}`,
      reuseExistingServer: false,
      timeout: 240_000,
    },
  ],
});
