import { defineConfig } from "@playwright/test";

// IR-1416: one screenshot per manual STD 3.0 case, from a LOCAL production build
// (`npm run preview:local`) against a local stack seeded with `seed_demo`.
// Never the deployed site, and never the run a log records.
export default defineConfig({
  testDir: ".",
  testMatch: /.*\.shots\.ts/,
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 180_000,
  expect: { timeout: 20_000 },
  reporter: [["list"]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:4173",
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 1.5,
    extraHTTPHeaders: { "X-Forwarded-Proto": "https" },
  },
});
