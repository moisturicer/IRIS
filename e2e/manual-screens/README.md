# STD 3.0 manual-case screenshots (IR-1416)

One screenshot per passed manual case in `docs/STD-v3.md`, written to
`docs/diagrams/std-v3/screens/M-<case>.png`. They illustrate the cases; the
results are the manual run's (L-13), not these scripts'.

They run against a **local** build, never the deployed site:

1. A local stack at the pin with `seed_demo` (`docker compose up`, then
   `manage.py seed_demo`). The seed password comes from `support/accounts.ts`.
2. `npm run preview:local` in `frontend/` (port 4173).
3. From `e2e/`: `E2E_BASE_URL=http://localhost:4173 npx playwright test -c manual-screens/playwright.config.ts`

Three cases need more than that:

- **STD-4.2-04** (live updates) needs the backend under ASGI, as in production
  (ADR-017); Django's development server buffers the live stream. Run uvicorn
  on another port and point a second preview at it with `PREVIEW_PORT` and
  `VITE_PROXY_TARGET`.
- **STD-3.4-23** and **STD-NFR-S2-03** run only with `SHOTS_SPECIAL_BACKEND=1`,
  against a backend started with `RESUBMISSION_POLICY=restart_all` and
  `SESSION_IDLE_TIMEOUT_MINUTES=2`. Put the settings back afterwards.

`STD-3.7-06` calls `manage.py review_clock_for_testing` through
`docker compose -p iris-shots exec`; set `SHOTS_COMPOSE_DIR` to the checkout
the stack runs from. `STD-2.5-04` renders the downloaded PDF with pdf.js from
`frontend/node_modules`, or from `PDFJS_DIST`.
