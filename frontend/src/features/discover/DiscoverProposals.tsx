import { useEffect, useRef, useState } from "react";

import { isRequestTimeout } from "@/api/requestPolicy";
import { recordsApi } from "@/api/records";
import { EmptyState } from "@/components/shared/EmptyState";
import { LoadMore } from "@/components/shared/LoadMore";
import { ReadFailedState } from "@/components/shared/ReadFailedState";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/Select";
import { Skeleton } from "@/components/ui/Skeleton";
import { errorDetail } from "@/lib/errorDetail";
import type { ProposalSummary } from "@/types/records";

import type { FilterOption } from "./DiscoverFilterDropdown";
import { ProposalCard } from "./ProposalCard";
import { highlightTerms, searchTerms } from "./searchTerms";

interface DiscoverProposalsProps {
  /** What Discover's search box holds. */
  query: string;
  areas: FilterOption[];
  onClearSearch: () => void;
}

interface Found { proposals: ProposalSummary[]; count: number; page: number; hasMore: boolean }

/** Discover's Proposals tab: the open ones, newest first, by word and Area (ADR-032 §8, IR-1459). */
export function DiscoverProposals({ query, areas, onClearSearch }: DiscoverProposalsProps) {
  const [area, setArea] = useState("");
  const [found, setFound] = useState<Found | null>(null);
  const [failure, setFailure] = useState<unknown>(null);
  const [moreFailure, setMoreFailure] = useState<string | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const search = searchTerms(query).join(" ");
  // An answer to an earlier search or Area is dropped.
  const asked = useRef(0);

  const read = (page: number) =>
    recordsApi.proposals({ page, search: search || undefined, classification: area || undefined }).then(({ data }): Found => {
      if (!Array.isArray(data.results)) throw new Error("Unexpected proposals response");
      return { proposals: data.results, count: data.count, page, hasMore: Boolean(data.next) };
    });

  useEffect(() => {
    const current = ++asked.current;
    setFound(null);
    setFailure(null);
    setMoreFailure(null);
    setLoadingMore(false);
    read(1).then(
      (first) => { if (current === asked.current) setFound(first); },
      (error: unknown) => { if (current === asked.current) setFailure(error ?? true); },
    );
    return () => { asked.current += 1; };
    // `read` is fully described by the search and the Area.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search, area, attempt]);

  const loadMore = async () => {
    if (!found) return;
    const current = asked.current;
    setLoadingMore(true);
    setMoreFailure(null);
    try {
      const next = await read(found.page + 1);
      if (current !== asked.current) return;
      const seen = new Set(found.proposals.map((proposal) => proposal.id));
      setFound({ ...next, proposals: [...found.proposals, ...next.proposals.filter((proposal) => !seen.has(proposal.id))] });
    } catch (error) {
      if (current === asked.current) setMoreFailure(errorDetail(error, "More proposals didn't load."));
    } finally {
      if (current === asked.current) setLoadingMore(false);
    }
  };

  return (
    <section aria-label="Open proposals" className="mt-4">
      <p className="text-body text-ink-quiet">
        Proposals still in review, whose teams chose to be found. They aren't finished or approved research.
      </p>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        {/* A fixed width, so choosing an Area never resizes the box (IR-1313). */}
        <div className="w-full sm:w-96">
          <Select label="Area" inline value={area} onChange={(event) => setArea(event.target.value)} className="min-h-11">
            <option value="">All Areas</option>
            {areas.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
          </Select>
        </div>
        <p role="status" className="text-small text-ink-quiet">
          {found && found.count > 0 && (
            <><b className="font-semibold tabular-nums text-ink">{found.count}</b> {found.count === 1 ? "proposal" : "proposals"}</>
          )}
        </p>
      </div>
      <div className="mt-3">
        {failure ? (
          <ReadFailedState interrupted={isRequestTimeout(failure)} what="proposals" title="We couldn't load proposals"
            error={failure} onRetry={() => setAttempt((n) => n + 1)} />
        ) : !found ? (
          <Skeleton rows={4} label="Loading proposals…" onRetry={() => setAttempt((n) => n + 1)} />
        ) : found.proposals.length === 0 ? (
          <EmptyState framed icon="fa-filter-circle-xmark" title="No open proposal matches"
            message="Try another word, or all Areas."
            action={(search || area) ? (
              <Button type="button" variant="outline" onClick={() => { setArea(""); onClearSearch(); }}>Show all proposals</Button>
            ) : undefined} />
        ) : (
          <>
            <ul aria-label="Open proposals" className="grid gap-3">
              {found.proposals.map((proposal) => (
                <li key={proposal.id}>
                  <ProposalCard proposal={proposal} highlight={(text) => highlightTerms(text, query)} />
                </li>
              ))}
            </ul>
            <LoadMore className="mt-8" hasMore={found.hasMore} error={moreFailure} loading={loadingMore} onLoadMore={() => void loadMore()} />
          </>
        )}
      </div>
    </section>
  );
}
