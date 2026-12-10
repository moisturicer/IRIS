# SPMP v2.0 and 2.1 figures (IR-1368)

The five figures of [`docs/SPMP-v2.md`](../../SPMP-v2.md): the plan as carried out. Each PNG in `png/` is drawn from a data file in `src/` by the SPMP v1.0 renderer ([`../spmp/render.mjs`](../spmp/render.mjs)), in Section D's style. Each source's first line and each figure's caption name the records it comes from (Jira, Git, ADRs, the SDLC and the validation form).

To re-render (Node 18 or later):

```bash
cd docs/diagrams/section-d/tools && npm ci
cd ../../spmp-v2 && DIAGRAM_SRC=src DIAGRAM_OUT=png node ../spmp/render.mjs
```

Version 2.1 (10 December 2026) changes only Figure 5.2-2: the second-semester bar runs to 9 December, two rows add the work after the validation (7–9 December) and commit `78c45730`, and the SRS v2 row says it was re-fixed on 10 December. The other four figures are unchanged.
