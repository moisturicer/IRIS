// Build the frontend for production and serve it against the local stack (IR-1250):
//   cd frontend && npm run preview:local   →   http://localhost:4173
//
// Use it to judge looks and speed, since the dev server is many times slower; it does not reload on change.
// Builds into dist-local/, never dist/ (CI's bundle scan reads dist/), skips the type check, and proxies
// /api to the local backend on port 8000.
import { pathToFileURL } from "node:url";

export function localPreviewSettings(env) {
  return {
    outDir: "dist-local",
    port: Number(env.PREVIEW_PORT ?? 4173),
    strictPort: true,
    env: {
      // 127.0.0.1, not localhost: on Windows "localhost" tries IPv6 first and
      // added ~190 ms to every API request (IR-1250).
      VITE_PROXY_TARGET: env.VITE_PROXY_TARGET ?? "http://127.0.0.1:8000",
    },
  };
}

async function main() {
  const settings = localPreviewSettings(process.env);
  // vite.config.ts reads these when it loads, for both the build and the preview proxy.
  Object.assign(process.env, settings.env);
  const { build, preview } = await import("vite");

  console.log(`Building the production frontend into ${settings.outDir}/ …`);
  await build({ build: { outDir: settings.outDir, emptyOutDir: true }, logLevel: "warn" });

  const server = await preview({
    build: { outDir: settings.outDir },
    preview: { port: settings.port, strictPort: settings.strictPort },
  });
  console.log(`\nProduction build at http://localhost:${settings.port}/  (API → ${settings.env.VITE_PROXY_TARGET})`);
  console.log("It does not reload on a change: stop it (Ctrl+C) and run it again.\n");
  server.printUrls();
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((error) => {
    console.error(error);
    process.exit(1);
  });
}
