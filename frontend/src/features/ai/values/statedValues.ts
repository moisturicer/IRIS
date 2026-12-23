/**
 * Values a paper states, checked by the AI runtime against the cited passages (IR-1449, IR-1450).
 *
 * They come from the answer's own table. `readStated` keeps only what this page
 * can draw in full; anything else stays the table it was.
 */
export interface StatedRow {
  label: string;
  /** One value per column, as the paper prints it: "3.30", never 3.3. */
  values: string[];
  /** The citation marks of this row, as numbered in the answer. */
  citations: number[];
  /** The row's own number, when the rows are years or increasing values. */
  at?: string;
}

export interface StatedValues {
  row_name: string;
  columns: string[];
  unit: string | null;
  rows: StatedRow[];
  /** The reader asked for the chart without its table. */
  chart_only: boolean;
}

export const MAX_SERIES = 3;
const NUMBER = /^-?\d+(?:\.\d+)?$/;
const text = (v: unknown): v is string => typeof v === "string" && v.trim() !== "";

function drawable(fact: unknown): fact is StatedValues & { kind: string } {
  if (typeof fact !== "object" || fact === null) return false;
  const f = fact as Record<string, unknown>;
  if (f.kind !== "stated_values" || typeof f.row_name !== "string" || !(f.unit === null || text(f.unit))) return false;
  if (!Array.isArray(f.columns) || !f.columns.every(text) || f.columns.length < 1 || f.columns.length > MAX_SERIES) return false;
  if (!Array.isArray(f.rows) || f.rows.length < 2) return false;
  const wide = f.columns.length;
  return f.rows.every((r) => text(r?.label) && Array.isArray(r.values) && r.values.length === wide
      && r.values.every((v: unknown) => typeof v === "string" && NUMBER.test(v))
      && Array.isArray(r.citations) && r.citations.every((n: unknown) => Number.isInteger(n)))
    && (f.rows.every((r) => r.at === undefined) || f.rows.every((r) => typeof r.at === "string" && NUMBER.test(r.at)));
}

/** The checked tables among a Turn's stored facts. */
export function readStated(facts: unknown): StatedValues[] {
  if (!Array.isArray(facts)) return [];
  return facts.filter(drawable).map(({ row_name, columns, unit, rows, chart_only }) => ({
    row_name, columns, unit, chart_only: chart_only === true,
    rows: rows.map(({ label, values, citations, at }) => ({ label, values, citations, ...(at === undefined ? {} : { at }) })),
  }));
}

/** Units written against the number: 1.31×, 85%, but 12 ms. */
const ATTACHED = new Set(["×", "%", "‰", "°"]);

/** A value with its unit; `short` leaves out a unit that would not fit above a column. */
export function withUnit(value: string | number, unit: string | null, short = false): string {
  if (!unit) return String(value);
  return ATTACHED.has(unit) ? `${value}${unit}` : short ? String(value) : `${value} ${unit}`;
}
