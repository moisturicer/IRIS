# SPMP v1.0 figures (IR-1357)

The five figures of [`docs/SPMP.md`](../../SPMP.md). Each PNG in `png/` is drawn by `render.mjs` from a data file in `src/`, with Section D's typeface, colours and sizes. The first lines of each source and the caption under each figure name the planning documents it comes from.

| Figure | Page | Drawn from |
|---|---|---|
| SPMP-1 External structure | portrait | SRS 1.0, Software Engineering Plan, Project Planning |
| SPMP-2 Internal structure | portrait | Project Planning B4 and B6, SDLC Process |
| SPMP-3 Work breakdown structure | landscape | Software Engineering Plan, section 4 |
| SPMP-4 Planned schedule | landscape | Project Planning B5, read cell by cell |
| SPMP-5 Process model | landscape | SDLC Process, sections 1 and 8 |

They show the plan of March-May 2026, not the system as built. To re-render (Node 18 or later):

```bash
cd docs/diagrams/section-d/tools && npm ci
cd ../../spmp && node render.mjs
```
