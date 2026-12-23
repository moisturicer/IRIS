const ACCENT = "rgb(var(--iris-accent))";
const QUIET = "rgb(var(--iris-ink-quiet))";
const SURFACE = "rgb(var(--iris-surface))";
/** Opaque, so the grid does not show through a column. */
const GREY = `color-mix(in srgb, ${QUIET} 65%, ${SURFACE})`;

/**
 * Up to three columns of one table: maroon, a mid grey, and maroon in outline
 * (DESIGN.md, the Four Inks Rule). The outline tells the third apart without colour.
 */
export const SERIES = [
  { fill: ACCENT, stroke: ACCENT, strokeWidth: 0, dash: undefined },
  { fill: GREY, stroke: GREY, strokeWidth: 0, dash: "6 4" },
  { fill: SURFACE, stroke: ACCENT, strokeWidth: 2, dash: "2 4" },
] as const;
