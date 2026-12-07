# IR-1378 verification evidence

The semantic palette’s WCAG contrast calculations are exercised by `frontend/src/components/ui/surfaceRoles.test.ts`. It evaluates text, control boundaries, focus, status, search matches, annotations and paper roles against both resolved palettes. `frontend/src/store/theme.test.ts` checks Light/Dark/System preference restore, system changes, explicit selection, unavailable storage, and synchronous theme resolution.

`dark-sign-in.png` and `light-sign-in.png` are Edge screenshots at 1440 × 1000 CSS pixels. The browser emulated the corresponding color scheme and selected the same explicit theme through the first-party bootstrap. The rendered entry screen was visually reviewed in both themes.

Feature-specific regression tests for migrated AI, research, and role workspace features ran on this branch's `origin/main`, which contains PRs #1061–#1065. The screenshots cover the public entry surface. Authenticated role workflows and full cross-screen visual comparison require a seeded application environment, which was not available during this local run. GitHub CI is the integration verification source for the merged feature migrations. Human visual review across authenticated roles remains a review item.
