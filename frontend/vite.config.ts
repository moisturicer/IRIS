import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    port: 5173,
    // Docker bind mounts on Windows/macOS send no inotify events, so docker-compose.yml opts into polling.
    watch: process.env.VITE_USE_POLLING
      ? { usePolling: true, interval: 300 }
      : undefined,
    proxy: {
      // The AI runtime sits behind the nginx edge, which adds the grant check and gateway secret (IR-957,
      // IR-1240). Keys match by prefix in insertion order, so this stays above "/api".
      "/api/v1/ai/runtime": {
        target: process.env.VITE_RUNTIME_PROXY_TARGET ?? "http://localhost:8080",
        // Same reason as "/api" below: the edge builds the grant check's Host
        // from the browser's.
        changeOrigin: false,
      },
      "/api": {
        target: process.env.VITE_PROXY_TARGET ?? "http://localhost:8000",
        // Keep the browser's Host (localhost) so Django's ALLOWED_HOSTS stays
        // unchanged; rewriting it to "backend:8000" is rejected with a 400.
        changeOrigin: false,
      },
    },
  },
});
