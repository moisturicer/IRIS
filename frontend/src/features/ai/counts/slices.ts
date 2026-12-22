import type { CountRow } from "./breakdown";

/** Slices drawn before the rest are gathered as "Other". */
const SLICES = 6;

/** One maroon, lighter with each slice (DESIGN.md, the Four Inks Rule); the list beside the pie names them. */
const STEPS = [1, 0.8, 0.62, 0.47, 0.34, 0.23];

export function sliceFill(index: number, row: Pick<CountRow, "missing"> & { other?: true }) {
  if (row.missing || row.other) return { fill: "rgb(var(--iris-ink-quiet))", fillOpacity: row.missing ? 0.25 : 0.5 };
  return { fill: "rgb(var(--iris-accent))", fillOpacity: STEPS[index] ?? STEPS[STEPS.length - 1] };
}

/** The rows as slices: none empty, the smallest gathered into "Other". */
export function slices(rows: readonly CountRow[]): (CountRow & { other?: true })[] {
  const named = rows.filter((r) => !r.missing && r.count > 0);
  const missing = rows.filter((r) => r.missing);
  if (named.length <= SLICES) return [...named, ...missing];
  const largest = new Set([...named].sort((a, b) => b.count - a.count).slice(0, SLICES - 1));
  const rest = named.filter((r) => !largest.has(r));
  return [...named.filter((r) => largest.has(r)),
    { label: `Other (${rest.length})`, count: rest.reduce((n, r) => n + r.count, 0), question: null, other: true }, ...missing];
}
