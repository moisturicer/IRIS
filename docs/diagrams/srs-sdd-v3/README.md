# SRS v3 / SDD v3 figures (IR-1366)

The figures for `docs/SRS-v3.md` and `docs/SDD-v3.md`, which keep v1's structure: every SRS feature has a use-case diagram, activity diagrams and screens, and every SDD feature has screens, a class diagram, sequence diagrams and a schema. Section D figures (`../section-d/`) are reused where they fit (D-14, D-16, D-17, D-18, D-20, D-21).

| Folder / prefix | What | How it is made |
|---|---|---|
| `png/U-*` | Use-case diagram per SRS feature (47) | `tools/usecases.py` → `tools/gen_v3.py` |
| `png/A-*` | Activity diagrams per SRS feature (50) | `tools/activities.py` |
| `png/Q-*` | Sequence diagram per SDD feature (45) | `tools/sequences.py` |
| `png/C-*` | Class diagrams per SDD feature group (24) | `tools/classes.py` |
| `png/E-*` | Schema extracts per feature group (19) | `tools/schemas.py`, generated from the Django models |
| `png/V-03`…`V-06` | Record states; clearance-aware resubmission; sign-in and refresh; live hints | `src/V-*.mjs`, by hand |
| `screens/S-*` | Screens of a **local build** (45) | `tools/screenshots.mjs` |
| `../srs-sdd-v2/v1-kept/` | The 11 v1 figures still accurate, unchanged; v3 links to v2's copies | copied from v1's embedded images |

Every diagram is drawn from the code at `78c45730`. The text of 6 December 2026 had six diagrams of two requirements specified and not built (Advisers' required documents and dark mode); they are replaced by diagrams of what was built: `U-2.9`, `A-2.9`, `Q-2.9` show templates on document requests (IR-1381), and `U-7.4`, `A-7.4`, `Q-7.4` show dark mode as built (IR-1371 to IR-1378).

Every diagram is drawn by the Section D renderer, so the typeface, sizes and colours match Section D. Activity diagrams name who does each action on its first line, the UML alternative to v1's swimlane columns.

v2's figures stay in `../srs-sdd-v2/`, fixed at `93bf89f4`. This folder started as a copy of it; every diagram here is drawn at `78c45730`.

## Re-rendering the diagrams

Needs Python 3 and Node 18 or later.

```bash
python docs/diagrams/section-d/tools/extract_models.py      # models.json, for the schema extracts
python docs/diagrams/srs-sdd-v3/tools/gen_v3.py             # tools/*.py → src/*.json
cd docs/diagrams/section-d/tools && npm ci
DIAGRAM_SRC=../../srs-sdd-v3/src DIAGRAM_OUT=../../srs-sdd-v3/png node render.mjs
```

Name a prefix to redraw only some (`… node render.mjs U-3 Q-3.4`). The command fails if a diagram is wider than its page.

## Retaking the screens

They show a production build of this repository on a local machine, never the live site, and every caption says so. The record ids in the script are those of a freshly seeded database. Start the local stack with `seed_demo` data, then:

```bash
cd frontend && npm run preview:local        # serves http://localhost:4173
cd e2e && IRIS_DEMO_PASSWORD=… node ../docs/diagrams/srs-sdd-v3/tools/screenshots.mjs [S-3 …]
```

The password comes from the environment and never appears in a file or an image; sign-in screens are taken empty or with a deliberately wrong password. `IRIS_PREVIEW_URL` points at another port if 4173 is taken. `IRIS_SCREENSHOT_UPLOAD`, a path to a small placeholder PDF, makes S-3.5 upload it first so the screen shows a held file; each run adds one more upload. The same file is attached in S-2.9's request dialog, which is never sent. The step `_send-held-upload`, which takes no picture, then sends it, so S-3.5c shows it *Supplied* and *New*. Seeded papers carry no manuscript file, so before S-2.5a give paper 2 one in the throwaway database (for example `record.abstract_file.save(...)` in `manage.py shell`); without it the paper has no Paper tab and no *Request download*.

Some shots change the throwaway database: S-2.10 adds a record type, S-2.12a adds a publication entry that S-2.12b then shows waiting, and S-7.4b sets the student's browser to Dark (the step `_light-again` sets it back). A first visit to a page may start that role's tour; every shot but S-7.3b skips it. To aim the preview at a backend on another port, set `VITE_PROXY_TARGET` (for example `http://127.0.0.1:8010`) and `PREVIEW_PORT`.
