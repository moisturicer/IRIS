# SPMP v2.0 figures (IR-1368)

The five figures of [`docs/SPMP-v2.md`](../../SPMP-v2.md): the plan as carried out. Each PNG in `png/` is drawn from a data file in `src/` by the SPMP v1.0 renderer ([`../spmp/render.mjs`](../spmp/render.mjs)), in Section D's style. Each source's first line and each figure's caption name the records it comes from (Jira, Git, ADRs, the SDLC and the validation form).

To re-render (Node 18 or later):

```bash
cd docs/diagrams/section-d/tools && npm ci
cd ../../spmp-v2 && DIAGRAM_SRC=src DIAGRAM_OUT=png node ../spmp/render.mjs
```
