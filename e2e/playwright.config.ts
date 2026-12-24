import { defineConfig, devices } from "@playwright/test";

// IR-631: one pinned build, one browser, one journey at a time.
//
// Serial because every journey shares one database, one set of Celery workers and
// one Mailpit inbox. Deliberate concurrency lives in specs/06-integrity, made with
// simultaneous API requests.
//
// No retries: a journey that passes on its second attempt has not passed.

const baseURL = process.env.E2E_BASE_URL ?? `http://localhost:${process.env.E2E_PORT ?? "8090"}`;

export default defineConfig({
  testDir: "./specs",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  forbidOnly: !!process.env.CI,
  timeout: 120_000,
  expect: { timeout: 15_000 },
  globalSetup: "./support/global-setup.ts",
  reporter: [
    ["list"],
    ["html", { open: "never", outputFolder: "playwright-report" }],
    ["json", { outputFile: "test-results/results.json" }],
  ],
  use: {
    baseURL,
    // Production settings redirect any request not marked as HTTPS, and this stack
    // runs without the TLS proxy (IR-847), so the run sends its header.
    extraHTTPHeaders: { "X-Forwarded-Proto": "https" },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],
});
