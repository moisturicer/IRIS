import { format, isValid, parseISO } from "date-fns";

/**
 * An exact count the AI runtime computed, as a reader may see it (IR-1441).
 *
 * The numbers come from code, never from the model's text. `readCounts` keeps
 * only what this page can draw and describe in full; anything else shows nothing.
 */
const FIELDS = {
  classification: "Area",
  psced: "PSCED area",
  record_type: "record type",
  year: "completion year",
  publication_year: "publication year",
} as const;
export type CountField = keyof typeof FIELDS;

export interface ExactCount {
  total: number;
  filters: Record<string, string | number | boolean>;
  group_by: CountField;
  groups: { value: string | number; count: number }[];
  /** Counted papers with no value for `group_by`. */
  ungrouped: number;
}

export interface CountRow {
  label: string;
  count: number;
  /** The follow-up that asks for these papers; null when there is nothing to ask. */
  question: string | null;
  /** Papers with no value for the field: always last. */
  missing?: true;
}

export interface Breakdown {
  title: string;
  years: boolean;
  total: number;
  /** What was counted, in words. */
  scope: string;
  /** In natural order for years, largest first for names. */
  rows: CountRow[];
}

const YEAR_FIELDS: readonly CountField[] = ["year", "publication_year"];
const FILTERS = new Set(["classification", "psced", "record_type", "is_ip", "year_from", "year_to",
  "published_from", "published_to", "added_from", "added_to"]);
/** Rows shown before "Show all". */
export const FEW = 10;

const whole = (n: unknown): n is number => Number.isInteger(n) && (n as number) >= 0;

function drawable(fact: unknown): fact is ExactCount & { kind: string } {
  if (typeof fact !== "object" || fact === null) return false;
  const f = fact as Record<string, unknown>;
  if (f.kind !== "exact_count" || typeof f.group_by !== "string" || !(f.group_by in FIELDS)) return false;
  if (typeof f.filters !== "object" || f.filters === null || !Object.keys(f.filters).every((k) => FILTERS.has(k))) return false;
  const years = YEAR_FIELDS.includes(f.group_by as CountField);
  return whole(f.total) && f.total > 0 && whole(f.ungrouped) && Array.isArray(f.groups) && f.groups.length > 1
    && f.groups.every((g) => whole(g?.count) && (years ? whole(g.value) : typeof g.value === "string" && g.value.trim() !== ""));
}

/** The breakdowns among a Turn's stored facts. */
export function readCounts(facts: unknown): ExactCount[] {
  if (!Array.isArray(facts)) return [];
  return facts.filter(drawable).map(({ total, filters, group_by, groups, ungrouped }) =>
    ({ total, filters, group_by, groups, ungrouped }));
}

const day = (iso: unknown) => {
  const date = parseISO(String(iso));
  return isValid(date) ? format(date, "d MMM yyyy") : String(iso);
};

function range(verb: string, from: unknown, to: unknown, at = "in", show: (v: unknown) => string = String): string | null {
  if (from != null && to != null) return from === to ? `${verb} ${at} ${show(from)}` : `${verb} from ${show(from)} to ${show(to)}`;
  if (from != null) return `${verb} ${at} ${show(from)} or later`;
  return to != null ? `${verb} ${at} ${show(to)} or earlier` : null;
}

/** The filters as the end of "papers that …". */
function described(filters: ExactCount["filters"]): string {
  const f = filters;
  const clauses = [
    f.classification != null && `are in the Area “${f.classification}”`,
    f.psced != null && `are in the PSCED area “${f.psced}”`,
    f.record_type != null && `have the record type “${f.record_type}”`,
    f.is_ip != null && (f.is_ip ? "are flagged as IP" : "are not flagged as IP"),
    range("were completed", f.year_from, f.year_to),
    range("were published", f.published_from, f.published_to),
    range("were added", f.added_from, f.added_to, "on", day),
  ].filter((c): c is string => !!c);
  return clauses.length < 2 ? clauses.join("") : `${clauses.slice(0, -1).join(", ")} and ${clauses.at(-1)}`;
}

function narrowed({ filters, group_by }: ExactCount, value: string | number): ExactCount["filters"] {
  if (group_by === "year") return { ...filters, year_from: value, year_to: value };
  if (group_by === "publication_year") return { ...filters, published_from: value, published_to: value };
  return { ...filters, [group_by]: value };
}

export function breakdown(count: ExactCount): Breakdown {
  const years = YEAR_FIELDS.includes(count.group_by);
  const found = new Map(count.groups.map((g) => [g.value, g.count]));
  let values = [...found.keys()];
  if (years) {
    const [first, last] = [Math.min(...(values as number[])), Math.max(...(values as number[]))];
    values = Array.from({ length: last - first + 1 }, (_, i) => first + i);
  }
  const rows: CountRow[] = values.map((value) => {
    const papers = found.get(value) ?? 0;
    return { label: String(value), count: papers, question: papers ? `Which papers ${described(narrowed(count, value))}?` : null };
  });
  if (!years) rows.sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));
  if (count.ungrouped) rows.push({ label: "Not recorded", count: count.ungrouped, question: null, missing: true });
  const filters = described(count.filters);
  return {
    title: `Papers by ${FIELDS[count.group_by]}`, years, total: count.total, rows,
    scope: `${count.total.toLocaleString("en")} papers you can see${filters && ` that ${filters}`}`,
  };
}

export type RowOrder = "natural" | "count";

/** The rows to draw: the latest years or the largest names, in the order asked for. */
export function shownRows({ rows, years }: Breakdown, { order, all }: { order: RowOrder; all: boolean }) {
  const recorded = rows.filter((r) => !r.missing);
  const kept = all ? recorded : years ? recorded.slice(-FEW) : recorded.slice(0, FEW);
  const sorted = [...kept].sort((a, b) =>
    (order === "count" ? b.count - a.count : 0) || a.label.localeCompare(b.label, "en", { numeric: true }));
  return { rows: [...sorted, ...rows.filter((r) => r.missing)], hidden: recorded.length - kept.length };
}

export function shareLabel(part: number, total: number): string {
  const share = (part / total) * 100;
  if (share > 0 && share < 1) return "<1%";
  return share > 99 && share < 100 ? ">99%" : `${Math.round(share)}%`;
}
