import { Link } from "react-router-dom";
import type { AnswerListing, CandidateRow, CandidateState } from "@/types/ai";
import { cn } from "@/lib/utils";

/** What each state says, in words: colour and icons never carry it alone (IR-546). */
export const STATE_LABEL: Record<CandidateState, string> = {
  pending: "Relevance pending",
  included: "Matches",
  excluded: "Does not match",
  uncertain: "Uncertain",
  unassessed: "Could not be assessed",
};

const STATE_ICON: Record<CandidateState, string> = {
  pending: "fa-circle-notch animate-spin motion-reduce:animate-none text-disabled-ink",
  included: "fa-check text-accent",
  excluded: "fa-xmark text-disabled-ink",
  uncertain: "fa-circle-question text-ink-quiet",
  unassessed: "fa-triangle-exclamation text-ink-quiet",
};

export function candidateHref(row: CandidateRow): string {
  const page = row.source?.field === "passage" ? row.source.page : null;
  return `/records/${row.record_id}${page ? `?page=${page}` : ""}`;
}

function Item({ row }: { row: CandidateRow }) {
  const label = STATE_LABEL[row.state];
  return (
    <li className="flex items-baseline gap-2 text-sm">
      <i aria-hidden className={cn("fas text-2xs shrink-0", STATE_ICON[row.state])} />
      <span className="min-w-0">
        <Link to={candidateHref(row)} className="text-accent hover:underline">
          {row.restricted ? "A paper IRIS may not read" : row.title}
        </Link>
        <span className="text-xs text-ink-quiet"> · {label}</span>
        {row.quote && (
          <q className="block text-xs italic text-ink-quiet">{row.quote}</q>
        )}
      </span>
    </li>
  );
}

/**
 * The candidates while they are screened (IR-546): each paper appears at once
 * as "Relevance pending" and moves to its state by record id, so a repeat or a
 * reconnect never adds a card. Names and states only -- no model text. How
 * many are checked is said by the stream's one live line, not here (IR-570).
 */
export function LiveCandidates({ candidates, compact = false }: { candidates: CandidateRow[]; compact?: boolean }) {
  if (candidates.length === 0) return null;
  return (
    <section aria-label="Candidate papers" className={compact ? "mt-1 mb-2" : "mt-1 mb-3"}>
      <p className="text-xs font-medium text-ink-quiet">Candidate papers</p>
      <ul aria-label="Candidates" className="mt-1.5 space-y-1">
        {candidates.map((row) => (
          <Item key={row.record_id} row={row} />
        ))}
      </ul>
    </section>
  );
}

/** A finished listing: the matches first, every other candidate behind a disclosure. */
export function CandidateList({ listing }: { listing: AnswerListing }) {
  const rows = listing.candidates ?? [];
  const matches = rows.filter((row) => row.state === "included");
  const others = rows.filter((row) => row.state !== "included");
  return (
    <div className="mt-3">
      <p className="text-sm text-ink-quiet">{listing.wording}</p>
      {matches.length > 0 && (
        <ul aria-label="Matching papers" className="mt-2 space-y-1">
          {matches.map((row) => (
            <Item key={row.record_id} row={row} />
          ))}
        </ul>
      )}
      {others.length > 0 && (
        <details className="mt-2">
          <summary className="cursor-pointer text-xs font-medium text-ink-quiet hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40 rounded-control">
            {`Other candidates (${others.length})`}
          </summary>
          <ul aria-label="Other candidates" className="mt-1.5 space-y-1">
            {others.map((row) => (
              <Item key={row.record_id} row={row} />
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
