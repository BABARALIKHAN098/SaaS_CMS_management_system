import { defineConfig, devices } from "@playwright/test";

const production = process.env.PORTAL_PRODUCTION_SMOKE === "1";
const baseURL = production ? "http://localhost:3100" : "http://localhost:3000";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  // The development server compiles routes on first navigation.
  expect: { timeout: 15_000 },
  use: {
    baseURL,
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: production ? "npm run start -- --port 3100" : "npm run dev",
    url: baseURL + "/login",
    reuseExistingServer: true,
  },
});
