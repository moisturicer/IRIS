import { cn } from "@/lib/utils";
import type { ClearanceStripEntry, ClearanceStripKind } from "@/types/records";

/**
 * Tone and icon per kind, and nothing else: every word on the strip is the server's (IR-374 invariant 15),
 * and it never works out which clearances a resubmission kept (IR-1083). Exhaustive, so a new kind fails
 * `tsc` until it has a look. Tones follow `statusTones` (IR-1290).
 */
const KIND_META: Record<ClearanceStripKind, { icon: string; tone: string }> = {
  // The thesis contribution: the shield the tracker's *Preserved* badge wears.
  kept:        { icon: "fa-shield-halved", tone: "text-cleared" },
  cleared:     { icon: "fa-check",         tone: "text-cleared" },
  reviewing:   { icon: "fa-hourglass-half", tone: "text-review" },
  unclaimed:   { icon: "fa-inbox",         tone: "text-ink" },
  revision:    { icon: "fa-rotate-left",   tone: "text-attention" },
  not_cleared: { icon: "fa-ban",           tone: "text-attention" },
};

interface ClearanceStripProps {
  /** Null or absent on a response that predates the field: nothing is drawn (F1). */
  entries?: ClearanceStripEntry[] | null;
  /**
   * One office per line instead of a wrapping row, for a phone card whose
   * entries carry a note ("Kept from v1") too long to share a line (IR-1291).
   */
  stacked?: boolean;
  className?: string;
}

/**
 * One line per specialist office on a record, the same on every list that names it (IR-1083). Draws
 * nothing when the server names no office. Colour and icon are never the only signal.
 */
export function ClearanceStrip({ entries, stacked = false, className }: ClearanceStripProps) {
  if (!Array.isArray(entries) || entries.length === 0) return null;

  return (
    <ul
      aria-label="Clearances"
      className={cn(
        "flex gap-y-1 text-label",
        stacked ? "flex-col items-start" : "flex-wrap items-center gap-x-4",
        className,
      )}
    >
      {entries.map((entry) => {
        const meta = KIND_META[entry.kind];
        return (
          <li key={`${entry.party}:${entry.kind}`} className={cn("inline-flex items-center gap-1.5 font-semibold", meta.tone)}>
            <i className={cn("fas text-3xs", meta.icon)} aria-hidden />
            <span>
              {entry.label}
              <span className="sr-only">:</span>
              {" "}
              {entry.text}
              {entry.note && <span className="font-normal text-ink-quiet"> · {entry.note}</span>}
            </span>
          </li>
        );
      })}
    </ul>
  );
}

/** Tolerates a response without the field. */
export function hasStrip(entries?: ClearanceStripEntry[] | null): entries is ClearanceStripEntry[] {
  return Array.isArray(entries) && entries.length > 0;
}
