/// <reference types="vitest" />
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import path from "path";

/**
 * A separate file from `vite.config.ts`, so nothing here can touch the dev server or build (IR-210). The `@`
 * alias is repeated to avoid loading that file's proxy and watcher config into tests.
 */
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    include: ["src/**/*.{test,spec}.{ts,tsx}"],
    // Off, so nothing depends on ambient types `tsc` would have to agree about.
    globals: false,
    restoreMocks: true,
    // Stops a hung render taking the job's whole timeout.
    testTimeout: 15000,
    // Required on Windows: the default `threads` pool died with `[vitest-worker]: Timeout calling "fetch"`
    // before collecting a test.
    pool: "forks",
    // Coverage runs only with `--coverage`. The floor is IR-912/IR-932: raise it by ticket, never lower it to
    // pass a run. Branches have no floor on purpose.
    coverage: {
      thresholds: { lines: 80, statements: 80, functions: 80 },
      provider: "v8",
      include: ["src/**/*.{ts,tsx}"],
      exclude: ["src/**/*.{test,spec}.{ts,tsx}", "src/test/**", "src/**/*.d.ts"],
      reporter: ["text-summary", "json-summary", "html"],
      reportsDirectory: "./coverage",
    },
  },
});
