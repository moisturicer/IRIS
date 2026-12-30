import { choosableAreas } from "@/lib/areas";
import { errorDetail } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { accountsApi } from "@/api/accounts";
import { recordsApi } from "@/api/records";
import { EmptyState } from "@/components/shared/EmptyState";
import { InterruptedState } from "@/components/shared/InterruptedState";
import { LoadingRegion } from "@/components/ui/LoadingRegion";
import { SkeletonBlock } from "@/components/ui/Skeleton";
import { isRequestTimeout } from "@/api/requestPolicy";
import { Spinner } from "@/components/ui/Spinner";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { SELECTED_SEGMENT } from "@/components/ui/highlightRoles";
import { PILL_PRIMARY, PILL_SECONDARY } from "@/components/ui/pillStyles";
import { PUBLISH_PARAM } from "@/features/publish/PublishDialog";
import { useFocusRefresh } from "@/hooks/useFocusRefresh";
import { canAuthor } from "@/lib/access";
import { useSidebarMode } from "@/lib/layout";
import { discoverTourSteps, TOUR_TARGETS } from "@/features/onboarding/studentTours";
import { usePageTour } from "@/features/onboarding/usePageTour";
import { ASK_PATH, askHandoffState } from "@/lib/askHandoff";
import { useAuthStore } from "@/store/auth.store";
import { cn } from "@/lib/utils";
import { IP_KIND_LABELS } from "@/types/records";
import type { DiscoverInterests, ForYouItem, RecordListItem } from "@/types/records";
import { ALL_VALUE, type FilterOption } from "./DiscoverFilterDropdown";
import {
  activeFilterCount,
  DiscoverFilterBar,
  HAS_IP,
  type DiscoverFilters,
} from "./DiscoverFilterBar";
import { DiscoverAreas, NO_AREAS, type AreaSelection } from "./DiscoverAreas";
import { DiscoverOrderSelect } from "./DiscoverOrderSelect";
import { DiscoverResultCard } from "./DiscoverResultCard";
import { DiscoverResultsHeader } from "./DiscoverResultsHeader";
import { DiscoverPeopleResults } from "./DiscoverPeopleResults";
import { DiscoverProposals } from "./DiscoverProposals";
import { DiscoverSearchComposer } from "./DiscoverSearchComposer";
import { DiscoverTabs } from "./DiscoverTabs";
import { PaperCiteModal } from "./PaperCiteModal";
import {
  DEFAULT_QUERY,
  discoverQueryKey,
  listParams,
  orderOf,
  parseDiscoverQuery,
  withOrder,
  writeDiscoverQuery,
  type DiscoverOrder,
  type DiscoverQuery,
} from "./discoverQuery";
import { looksLikeQuestion, searchTerms } from "./searchTerms";

const PAGE_SIZE = 12;
const COLUMNS_KEY = "iris.discover.columns";

type ColumnCount = 1 | 2 | 3;

/** The Papers / People switch shares the row's one control height (IR-1082): the
 *  chosen segment is white and raised (the Selected role), never maroon. On a
 *  phone each segment is an icon at 44 x 44 px, its name kept for screen readers
 *  (IR-1190); from `sm` it carries its word. */
const SEGMENT_TRACK = "inline-flex shrink-0 items-center rounded-control border border-divider/70 bg-disabled-surface p-0 sm:h-11 sm:p-0.5";
const segmentClass = (chosen: boolean) =>
  cn("inline-flex h-full min-h-11 min-w-11 items-center justify-center gap-2 rounded-control text-small font-semibold sm:min-h-0 sm:min-w-0 sm:px-4",
    COLOUR_TRANSITION, FOCUS_RING,
    chosen ? SELECTED_SEGMENT : "text-ink-quiet hover:bg-selected");

function readColumns(): ColumnCount {
  try {
    const saved = localStorage.getItem(COLUMNS_KEY);
    return saved === "2" || saved === "3" ? Number(saved) as ColumnCount : 1;
  } catch {
    return 1;
  }
}

/** The list endpoint's `max_page_size` is 100, so at most this many pages
 *  come back in one request when a reader returns. */
const MAX_RESTORED_PAGES = Math.floor(100 / PAGE_SIZE);

/**
 * Where a reader was in a query: how many pages they had loaded and how far
 * they had scrolled. Kept for this tab only, and only for the query it was
 * taken in, so Back or reload brings the same results back (IR-560).
 */
const POSITION_KEY = "iris.discover.position";

interface Position {
  key: string;
  pages: number;
  scrollY: number;
}

function readPosition(key: string): Position | null {
  try {
    const stored = JSON.parse(sessionStorage.getItem(POSITION_KEY) ?? "null") as Position | null;
    return stored && stored.key === key ? stored : null;
  } catch {
    return null;
  }
}

function writePosition(position: Position) {
  try {
    sessionStorage.setItem(POSITION_KEY, JSON.stringify(position));
  } catch {
    // Storage unavailable: Back starts at the first page, which is still correct.
  }
}

/**
 * Discover: find published research, and start a submission (IR-407, F2;
 * spec §4.3).
 *
 * One Sort chooses the order (IR-1187): Best is the For you feed (ADR-062), on
 * its cursor-based recommendation endpoint with an explanation per item;
 * Newest, Most viewed and Trending are the catalogue. Every order keeps the
 * catalogue filters; only the catalogue takes a search.
 * The URL holds the order and catalogue query (`discoverQuery.ts`), so Back,
 * reload and a copied link restore the view, and requests are fenced by it.
 */
export default function DiscoverPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  // react-router's functional `setSearchParams` builds from the URL of the
  // render that created it, so a timer must call the latest one: an older one
  // writes back a URL that predates anything set since (IR-554).
  const latestSetSearchParams = useRef(setSearchParams);
  latestSetSearchParams.current = setSearchParams;
  // The server says who authors (`can_author`, IR-1096), never the role name.
  const canPublish = useAuthStore((s) => canAuthor(s.user));
  // A phone's sidebar is behind Open menu, which the tour points at instead (IR-1342).
  const sidebarMode = useSidebarMode();

  const [records, setRecords] = useState<RecordListItem[]>([]);
  const [feedRecords, setFeedRecords] = useState<ForYouItem[]>([]);
  const [totalCount, setTotalCount] = useState<number | null>(null);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [feedNotice, setFeedNotice] = useState("");
  const [interests, setInterests] = useState<DiscoverInterests>({ classifications: [], psced: [] });
  const [interestOptions, setInterestOptions] = useState<DiscoverInterests>({ classifications: [], psced: [] });
  const [interestSelection, setInterestSelection] = useState<AreaSelection>(NO_AREAS);
  const [interestLoading, setInterestLoading] = useState(true);
  const [interestLoadFailed, setInterestLoadFailed] = useState<string | null>(null);
  const [interestSaving, setInterestSaving] = useState(false);
  const [interestError, setInterestError] = useState("");
  const [resetConfirming, setResetConfirming] = useState(false);
  const [resetting, setResetting] = useState(false);
  /** What the reader's last Not interested, Undo or reset did; Undo only for the last dismissal. */
  const [feedback, setFeedback] = useState<{ text: string; undo?: ForYouItem } | null>(null);
  const [feedbackError, setFeedbackError] = useState("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);
  /** The failed read got no answer in time (IR-914): offer Retry, not a refusal. */
  const [interrupted, setInterrupted] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  /* ── The query lives in the URL; this is its one parsed form ────────── */
  const query = useMemo(() => parseDiscoverQuery(searchParams), [searchParams]);
  const queryKey = discoverQueryKey(query);
  const { q: activeQuery, filters } = query;
  const feed = query.feed;
  const feedKey = `${queryKey}|mode=${feed}`;

  const [searchInput, setSearchInput] = useState(query.q);

  /* The box follows the URL when it changes underneath it -- the sidebar's
     Discover link, or Clear filters -- but never while the reader is typing,
     since only a change to `q` itself runs this. */
  useEffect(() => {
    setSearchInput((typed) => (typed.trim() === query.q ? typed : query.q));
  }, [query.q]);

  // UniLink links straight to the Proposals tab.
  const [tab, setTab] = useState(() => (searchParams.get("tab") === "proposals" ? "proposals" : "research"));
  // Whether any Proposal is open, whatever is searched for: with none there is
  // no tab. A failed read leaves Discover as it was.
  const [hasProposals, setHasProposals] = useState(false);
  useEffect(() => {
    let current = true;
    recordsApi.proposals({ page_size: 1 })
      .then(({ data }) => { if (current) setHasProposals(data.count > 0); })
      .catch(() => undefined);
    return () => { current = false; };
  }, []);
  const [discoverView, setDiscoverView] = useState<"papers" | "people">("papers");
  const [columns, setColumns] = useState<ColumnCount>(readColumns);
  const chooseColumns = (value: ColumnCount) => {
    setColumns(value);
    try { localStorage.setItem(COLUMNS_KEY, String(value)); } catch { /* Browsing still works without storage. */ }
  };
  const gridColumns = columns === 1
    ? "grid-cols-1"
    : columns === 2 ? "grid-cols-1 md:grid-cols-2" : "grid-cols-1 md:grid-cols-2 xl:grid-cols-3";
  const nextColumns = (columns === 3 ? 1 : columns + 1) as ColumnCount;

  const [classifications, setClassifications] = useState<FilterOption[]>([]);
  const [colleges, setColleges] = useState<FilterOption[]>([]);
  const [recordTypes, setRecordTypes] = useState<FilterOption[]>([]);
  const [years, setYears] = useState<string[]>([]);
  const [refLoading, setRefLoading] = useState(true);
  const [refFailed, setRefFailed] = useState<string | null>(null);
  const [refAttempt, setRefAttempt] = useState(0);

  const [citeRecord, setCiteRecord] = useState<RecordListItem | null>(null);

  /* A hand-edited or stale URL is corrected to what was understood. */
  useEffect(() => {
    const canonical = writeDiscoverQuery(searchParams, query);
    if (canonical.toString() !== searchParams.toString()) {
      setSearchParams(canonical, { replace: true });
    }
  }, [searchParams, query, setSearchParams]);

  /** Every query change goes through here, applied to the URL as it is when
   *  the change lands, so two changes in one tick both survive. */
  const updateQuery = useCallback(
    (change: (current: DiscoverQuery) => DiscoverQuery, options: { flushSync?: boolean } = {}) =>
      latestSetSearchParams.current(
        (prev) => writeDiscoverQuery(prev, change(parseDiscoverQuery(prev))),
        { replace: true, ...options },
      ),
    [],
  );
  const setFilters = (next: DiscoverFilters) => updateQuery((current) => ({ ...current, filters: next }));
  /** One order for the list (IR-1187). Best is For you, which never took a
   *  search, so choosing it clears the box, as its tab did. */
  const chooseOrder = (next: DiscoverOrder) => {
    setFeedNotice("");
    setFeedback(null);
    setFeedbackError("");
    updateQuery((current) => ({ ...withOrder(current, next), q: next === "best" ? "" : current.q }));
    if (next === "best") setSearchInput("");
  };

  useEffect(() => {
    let cancelled = false;
    setRefLoading(true);
    setRefFailed(null);

    Promise.allSettled([
      recordsApi.classifications(),
      accountsApi.colleges(),
      recordsApi.recordTypes(),
      // Years come from the whole catalogue, not the cards loaded so far, so a
      // Record beyond the first page can still be filtered to (IR-560).
      recordsApi.facets(),
    ])
      .then(([classRes, collegeRes, typeRes, facetRes]) => {
        if (cancelled) return;
        const failure = [classRes, collegeRes, typeRes, facetRes].find((r) => r.status === "rejected");
        setRefFailed(failure ? errorDetail(failure.reason, "Some filters couldn't load, so their lists may be incomplete.") : null);
        if (classRes.status === "fulfilled") {
          setClassifications(
            (classRes.value.data.results ?? []).map((c) => ({ value: String(c.id), label: c.name })),
          );
        }
        if (collegeRes.status === "fulfilled") {
          setColleges(
            (collegeRes.value.data.results ?? []).map((c) => ({ value: String(c.id), label: c.name })),
          );
        }
        if (typeRes.status === "fulfilled") {
          setRecordTypes(
            (typeRes.value.data.results ?? [])
              // A Proposal is never in the catalogue (IR-264, ADR-021 §13), so
              // a Proposal filter could only ever return an empty page.
              .filter((t) => t.name !== "Proposal")
              .map((t) => ({ value: String(t.id), label: t.name })),
          );
        }
        if (facetRes.status === "fulfilled") {
          setYears((facetRes.value.data.years ?? []).map(String));
        }
      })
      .finally(() => {
        if (!cancelled) setRefLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [refAttempt]);

  useEffect(() => {
    let cancelled = false;
    Promise.all([recordsApi.interests(), recordsApi.classifications(), recordsApi.pscedList()])
      .then(([saved, classes, psced]) => {
        if (cancelled) return;
        setInterests(saved.data);
        setInterestSelection({
          classification_ids: saved.data.classifications.map((x) => x.id),
          psced_ids: saved.data.psced.map((x) => x.id),
        });
        setInterestOptions({
          // A retired Area stays offered only to a reader who already chose it (IR-1397).
          classifications: choosableAreas(classes.data.results ?? [], saved.data.classifications.map((x) => x.id)),
          psced: psced.data.results ?? [],
        });
      })
      .catch((error: unknown) => { if (!cancelled) setInterestLoadFailed(errorDetail(error, "Areas couldn’t load. You can still browse the newest research; try setting them again later.")); })
      .finally(() => { if (!cancelled) setInterestLoading(false); });
    return () => { cancelled = true; };
  }, []);

  /* ── Debounce the search box into the query + the URL ───────────────── */
  useEffect(() => {
    const handle = setTimeout(() => {
      updateQuery((current) => {
        const q = searchInput.trim();
        return q === current.q ? current : { ...current, q, feed: "latest" };
      }, { flushSync: true });
    }, 300);

    return () => clearTimeout(handle);
    // Only the typed text starts the debounce; `updateQuery` reads the setter
    // through a ref, so it is the current one when the timer fires (IR-554).
  }, [searchInput, updateQuery]);

  /* ── Results, fenced by the query they were asked for ───────────────── */
  // Every response carries the generation it was requested in; a newer query
  // (or a retry) starts a new one, and anything older is dropped, Load more
  // included, so results from two queries can never mix.
  const generation = useRef(0);
  /** Dismissals not yet confirmed by the server, each resolving to whether it was
   *  stored. A page requested meanwhile may still carry the Record (IR-576). */
  const pendingDismissals = useRef(new Map<number, Promise<boolean>>());
  const withoutHidden = (rows: ForYouItem[]) => rows.filter((r) => !pendingDismissals.current.has(r.id));
  const restoreScrollTo = useRef<number | null>(null);
  /** Where the reader is, set only once this query's results are on screen:
   *  until then there is nothing of this query to return to. */
  const position = useRef<Omit<Position, "scrollY"> | null>(null);

  useEffect(() => {
    const current = ++generation.current;
    position.current = null;
    const restored = feed !== "for_you" ? readPosition(queryKey) : null;
    const pages = Math.min(Math.max(restored?.pages ?? 1, 1), MAX_RESTORED_PAGES);
    // A depth past the cap comes back shorter, so its scroll offset would land
    // somewhere the reader never was; start at the top instead.
    restoreScrollTo.current = restored && restored.pages <= MAX_RESTORED_PAGES ? restored.scrollY : null;

    setLoading(true);
    setFailed(null);
    setInterrupted(false);
    setLoadingMore(false);
    setLoadMoreFailed(null);
    setNextCursor(null);

    (feed === "for_you"
      ? recordsApi.forYou(undefined, listParams(query))
      : recordsApi.list({ ...listParams(query), page: 1, page_size: PAGE_SIZE * pages }))
      .then(({ data }) => {
        if (current !== generation.current) return;
        if (feed === "for_you") {
          const response = data as Awaited<ReturnType<typeof recordsApi.forYou>>["data"];
          setFeedRecords(withoutHidden(response.results ?? []));
          setNextCursor(response.next_cursor);
          setTotalCount(response.count ?? response.results.length);
          if (response.mode === "latest") {
            setFeedNotice("Choose an Area to get recommendations. Showing the latest research for now.");
          } else {
            setFeedNotice((notice) => notice.startsWith("This recommendation list changed") ? notice : "");
          }
          position.current = { key: feedKey, pages: 1 };
          return;
        }
        const list = data as Awaited<ReturnType<typeof recordsApi.list>>["data"];
        const results = list.results ?? [];
        setRecords(results);
        setFeedRecords([]);
        setTotalCount(list.count ?? results.length);
        // Whole pages only: if the server returned fewer rows than asked, the
        // next Load more re-reads the partial page and duplicates are dropped.
        const loaded = Math.max(1, Math.floor(results.length / PAGE_SIZE));
        setPage(loaded);
        position.current = { key: queryKey, pages: loaded };
      })
      .catch((error: unknown) => {
        if (current !== generation.current) return;
        setRecords([]);
        setTotalCount(null);
        setInterrupted(isRequestTimeout(error));
        setFailed(failureMessage(error));
      })
      .finally(() => {
        if (current === generation.current) setLoading(false);
      });
    // `query` is fully described by `feedKey`; keying on the string keeps an
    // unrelated URL change (the Publish dialog) from refetching.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [feedKey, attempt]);

  /* ── Read again when the tab is shown (ADR-073 amendment 2026-11-28) ── */
  // The catalogue reruns quietly at the depth already shown: no spinner, the
  // query, filters, tab and scroll stay, and a failed read keeps the results.
  // It waits while anything is loading, while the search box has focus or
  // holds text not yet searched, and on For you, whose cursor and dismissals
  // a fresh first page would reset. A Load more started meanwhile wins.
  const searchBox = useRef<HTMLDivElement>(null);
  const quietFence = useRef(0);
  const refreshQuietly = () => {
    if (feed === "for_you" || discoverView !== "papers") return;
    if (loading || loadingMore || failed) return;
    if (searchInput.trim() !== query.q) return;
    if (searchBox.current?.contains(document.activeElement)) return;
    const current = generation.current;
    const fence = ++quietFence.current;
    const depth = page;
    recordsApi.list({ ...listParams(query), page: 1, page_size: PAGE_SIZE * depth })
      .then(({ data }) => {
        if (current !== generation.current || fence !== quietFence.current) return;
        const results = data.results ?? [];
        setRecords(results);
        setTotalCount(data.count ?? results.length);
        const loaded = Math.max(1, Math.floor(results.length / PAGE_SIZE));
        setPage(loaded);
        position.current = { key: queryKey, pages: loaded };
      })
      .catch(() => { /* What is shown stays; the next look tries again. */ });
  };
  useFocusRefresh(refreshQuietly);

  const loadMore = useCallback(() => {
    quietFence.current += 1;
    const current = generation.current;
    const nextPage = page + 1;
    const loadingFeed = feed === "for_you";
    setLoadingMore(true);
    setLoadMoreFailed(null);
    (loadingFeed
      ? recordsApi.forYou(nextCursor ?? undefined, listParams(query))
      : recordsApi.list({ ...listParams(query), page: nextPage, page_size: PAGE_SIZE }))
      .then(({ data }) => {
        if (current !== generation.current) return;
        if (loadingFeed) {
          const response = data as Awaited<ReturnType<typeof recordsApi.forYou>>["data"];
          setFeedRecords((prev) => {
            const seen = new Set(prev.map((r) => r.id));
            return [...prev, ...withoutHidden(response.results ?? []).filter((r) => !seen.has(r.id))];
          });
          setNextCursor(response.next_cursor);
          setTotalCount(response.count);
          return;
        }
        const list = data as Awaited<ReturnType<typeof recordsApi.list>>["data"];
        setRecords((prev) => {
          const seen = new Set(prev.map((r) => r.id));
          return [...prev, ...(list.results ?? []).filter((r) => !seen.has(r.id))];
        });
        setPage(nextPage);
        position.current = { key: queryKey, pages: nextPage };
      })
      .catch((error: unknown) => {
        if (current !== generation.current) return;
        const response = (error as { response?: { status?: number; data?: { code?: string } } }).response;
        if (loadingFeed && (response?.status === 409 || response?.data?.code === "stale_cursor")) {
          setFeedNotice("This recommendation list changed. Refreshing it now.");
          setNextCursor(null);
          setAttempt((n) => n + 1);
        } else setLoadMoreFailed(errorDetail(error, "More results didn't load."));
      })
      .finally(() => {
        if (current === generation.current) setLoadingMore(false);
      });
  }, [page, query, queryKey, feed, nextCursor]);

  /* ── Remember where the reader is, for Back and reload ──────────────── */
  useEffect(() => {
    if (loading || restoreScrollTo.current === null) return;
    window.scrollTo(0, restoreScrollTo.current);
    restoreScrollTo.current = null;
  }, [loading]);

  // Saved when the reader leaves -- for a Record (unmount) or by reloading
  // (pagehide) -- with the scroll position as it is at that moment.
  useEffect(() => {
    const save = () => {
      if (position.current) writePosition({ ...position.current, scrollY: window.scrollY });
    };
    window.addEventListener("pagehide", save);
    return () => {
      window.removeEventListener("pagehide", save);
      save();
    };
  }, []);

  const filterOptions = useMemo(
    () => ({
      recordTypes: [{ value: ALL_VALUE, label: "Any type" }, ...recordTypes],
      colleges,
      classifications,
      // Both ends of the range choose from the catalogue's years, plus any year
      // the URL already holds that the catalogue no longer lists (IR-947).
      years: [
        { value: ALL_VALUE, label: "Any year" },
        ...[filters.yearFrom, filters.yearTo]
          .filter((y, i, all) => y !== ALL_VALUE && !years.includes(y) && all.indexOf(y) === i)
          .concat(years)
          .map((y) => ({ value: y, label: y })),
      ],
      ip: [
        { value: ALL_VALUE, label: "Any" },
        { value: HAS_IP, label: "Has IP" },
        ...Object.entries(IP_KIND_LABELS).map(([value, label]) => ({ value, label })),
      ],
    }),
    [recordTypes, colleges, classifications, years, filters.yearFrom, filters.yearTo],
  );

  /** Areas shape Best. Until there are Areas to choose (or the reader already holds some),
   *  their section of the Filters panel would hold nothing, so it is not drawn (IR-1082, IR-1188). */
  const hasAreas = interestOptions.classifications.length > 0 || interestOptions.psced.length > 0
    || interests.classifications.length > 0 || interests.psced.length > 0
    // A failed read still gets its section, so the reader is told why Areas are missing.
    || interestLoadFailed !== null;

  const openPublish = () =>
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev);
      next.set(PUBLISH_PARAM, "new");
      return next;
    });

  const narrowed = activeFilterCount(filters) > 0 || Boolean(activeQuery);

  const clearFilters = () => {
    setSearchInput("");
    updateQuery((current) => ({ ...DEFAULT_QUERY, sort: current.sort, feed: current.feed }));
  };

  const remaining = totalCount === null ? 0 : totalCount - records.length;
  const shownRecords: (RecordListItem & { reason?: ForYouItem["reason"] })[] = feed === "for_you" ? feedRecords : records;
  const shownRemaining = feed === "for_you" ? (nextCursor ? Math.max(1, (totalCount ?? 0) - feedRecords.length) : 0) : remaining;

  /* ── Not interested, Undo and reset (IR-576) ─────────────────────────── */
  const report = (text: string, undo?: ForYouItem) => {
    setFeedbackError("");
    setFeedback({ text, undo });
  };
  const adjustCount = (by: number) => setTotalCount((n) => (n === null ? n : n + by));

  // Removed at once; the server keeps the reader's next pages valid without it.
  const notInterested = (record: ForYouItem) => {
    const index = feedRecords.findIndex((r) => r.id === record.id);
    if (index < 0) return;
    const shownIn = generation.current;
    setFeedRecords((prev) => prev.filter((r) => r.id !== record.id));
    adjustCount(-1);
    report(`“${record.title}” won’t be recommended to you again.`, record);
    const stored = recordsApi.notInterested(record.id).then(() => true, (error: unknown) => {
      // Put it back only into the list it left; a reloaded feed already has the truth.
      if (shownIn === generation.current) {
        setFeedRecords((prev) => prev.some((r) => r.id === record.id)
          ? prev
          : [...prev.slice(0, index), record, ...prev.slice(index)]);
        adjustCount(1);
      }
      setFeedback((current) => (current?.undo?.id === record.id ? null : current));
      setFeedbackError(errorDetail(error, "That recommendation couldn’t be hidden. Please try again."));
      return false;
    }).finally(() => pendingDismissals.current.delete(record.id));
    pendingDismissals.current.set(record.id, stored);
  };

  // Undo restores it under a fresh feed, so the list is reloaded rather than patched.
  // It waits for the dismissal itself, or a fast Undo could land before it.
  const undoNotInterested = async (record: ForYouItem) => {
    setFeedbackError("");
    if (!(await (pendingDismissals.current.get(record.id) ?? true))) return;
    try {
      await recordsApi.undoNotInterested(record.id);
      report(`“${record.title}” is back in Best.`);
      setAttempt((n) => n + 1);
    } catch (error) {
      setFeedbackError(errorDetail(error, "Undo didn’t go through. Please try again."));
    }
  };

  /** Both finish by closing the Filters panel, as the Areas modal they replace did. */
  const resetInterests = async (closePanel: () => void) => {
    setResetting(true);
    setInterestError("");
    try {
      const { data } = await recordsApi.resetInterests();
      setInterests(data);
      setInterestSelection(NO_AREAS);
      closePanel();
      setResetConfirming(false);
      report("Your interests were reset. Your saved papers and folders are unchanged.");
      if (feed === "for_you") setAttempt((n) => n + 1);
    } catch (error) {
      setInterestError(errorDetail(error, "Your interests couldn’t be reset. Please try again."));
    } finally {
      setResetting(false);
    }
  };

  const saveInterests = async (closePanel: () => void) => {
    setInterestSaving(true);
    setInterestError("");
    try {
      const { data } = await recordsApi.updateInterests(interestSelection);
      setInterests(data);
      setInterestSelection({ classification_ids: data.classifications.map((x) => x.id), psced_ids: data.psced.map((x) => x.id) });
      closePanel();
      setFeedNotice("");
      updateQuery((current) => withOrder(current, "best"));
      if (feed === "for_you") setAttempt((n) => n + 1);
    } catch (error) {
      setInterestError(errorDetail(error, "Your Areas couldn’t be saved. Please try again."));
    } finally {
      setInterestSaving(false);
    }
  };

  /** People are searched by the same content words as papers. */
  const peopleQuery = useMemo(() => searchTerms(activeQuery).join(" "), [activeQuery]);

  /** Ask IRIS is offered for a question once its results are in, not while they load or if they failed. */
  const suggestAsk = !loading && !failed && looksLikeQuestion(activeQuery);
  // The student's first-visit tour (IR-1342), once the first read has settled.
  const tour = usePageTour("discover", { ready: !loading, steps: discoverTourSteps({ canPublish, phone: sidebarMode === "drawer" }) });

  /* Papers / People, Sort, Filters, the column toggle and Publish are ONE row
     under search (IR-1190): it never wraps and never scrolls sideways. On a
     phone Papers, People, Filters and Publish are icons that keep their names
     (`sr-only` until `sm`) and a 44 px target, and Sort gives up its visible
     label, so all of it fits 360 px; the Sort select is the one part that can
     shrink. Over People, Sort, Filters and the columns do not apply, so only
     the switch and Publish stay. */
  const papersView = discoverView === "papers";
  const resultsSwitch = (
    <div role="group" aria-label="Discover results" className={SEGMENT_TRACK}>
      {([ ["papers", "Papers", "fa-file-lines"], ["people", "People", "fa-users"] ] as const).map(([value, label, icon]) => (
        <button key={value} type="button" aria-pressed={discoverView === value} onClick={() => setDiscoverView(value)}
          className={segmentClass(discoverView === value)}>
          <i className={cn("fas text-label sm:hidden", icon)} aria-hidden />
          <span className="sr-only sm:not-sr-only">{label}</span>
        </button>
      ))}
    </div>
  );

  const research = (
    <>
      <div id={TOUR_TARGETS.discover.controls} role="group" aria-label="Discover controls" className="mt-4 flex items-center gap-2">
        {resultsSwitch}
        {papersView && <DiscoverOrderSelect value={orderOf(query)} onChange={chooseOrder} />}
        <div className="ml-auto flex shrink-0 items-center gap-2">
          {papersView && (
            <button type="button" onClick={() => chooseColumns(nextColumns)}
              aria-label={`${columns} ${columns === 1 ? "column" : "columns"}; switch to ${nextColumns}`}
              title={`${columns} ${columns === 1 ? "column" : "columns"}; switch to ${nextColumns}`}
              className={cn("hidden xl:inline-flex h-11 w-11 items-center justify-center rounded-control border border-field bg-surface text-ink-quiet hover:border-field hover:text-accent", COLOUR_TRANSITION, FOCUS_RING)}>
              <svg aria-hidden="true" viewBox="0 0 16 16" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
                <rect x="1.75" y="2.75" width="12.5" height="10.5" rx="2" />
                {columns === 2 && <path d="M8 2.75v10.5" />}
                {columns === 3 && <path d="M5.92 2.75v10.5M10.08 2.75v10.5" />}
              </svg>
            </button>
          )}
          {papersView && (
            <DiscoverFilterBar
              filters={filters}
              onChange={setFilters}
              options={filterOptions}
              loading={refLoading}
              resultCount={loading ? null : totalCount}
              areas={hasAreas ? (closePanel) => (
                <DiscoverAreas
                  options={interestOptions}
                  selection={interestSelection}
                  onSelectionChange={setInterestSelection}
                  loading={interestLoading}
                  loadFailed={interestLoadFailed}
                  error={interestError}
                  saving={interestSaving}
                  onSave={() => void saveInterests(closePanel)}
                  resetConfirming={resetConfirming}
                  onResetConfirmingChange={setResetConfirming}
                  resetting={resetting}
                  onReset={() => void resetInterests(closePanel)}
                />
              ) : undefined}
            />
          )}
          {canPublish && (
            <button id={TOUR_TARGETS.discover.publish} type="button" onClick={openPublish}
              className={cn(PILL_PRIMARY, FOCUS_RING, "h-11 min-w-11 shrink-0 !px-0 sm:!px-5")}>
              <i className="fas fa-plus text-label" aria-hidden />
              <span className="sr-only sm:not-sr-only">Publish</span>
            </button>
          )}
        </div>
      </div>
      {!papersView ? <DiscoverPeopleResults query={peopleQuery} /> : (
      <>
      {feedNotice && <p role="status" className="mt-3 text-small text-ink-quiet">{feedNotice}</p>}
      {feed === "for_you" && feedback && (
        <div className="mt-3 flex flex-wrap items-center gap-3 text-small text-ink-quiet">
          <p role="status">{feedback.text}</p>
          {feedback.undo && (
            <button type="button" onClick={() => void undoNotInterested(feedback.undo!)}
              className={cn("font-semibold text-accent underline-offset-2 hover:underline", FOCUS_RING)}>
              Undo
            </button>
          )}
        </div>
      )}
      {feed === "for_you" && feedbackError && <p role="alert" className="mt-3 text-small text-accent">{feedbackError}</p>}
      {refFailed && (
        <div role="alert" className="mb-3 flex flex-wrap items-center gap-3 text-small text-ink-quiet">
          {refFailed}
          <button type="button" onClick={() => setRefAttempt((n) => n + 1)} className={cn(PILL_SECONDARY, FOCUS_RING)}>
            Retry filters
          </button>
        </div>
      )}

      {/* A question gets one line above the results, not a permanent one (IR-1095). */}
      {suggestAsk && (
        <p className="mt-4 text-small text-ink-quiet">
          This looks like a question.{" "}
          <Link to={ASK_PATH} state={askHandoffState(activeQuery)}
            className={cn("font-semibold text-accent underline-offset-2 hover:underline", FOCUS_RING)}>
            Ask IRIS this question
          </Link>{" "}
          to get an answer from the research you can read.
        </p>
      )}

      {/* The count. Always mounted, so its live region exists before a count lands in it. */}
      <DiscoverResultsHeader count={loading || failed ? null : totalCount} />

      <div className="mt-3">
      {loading ? (
        <ResultsSkeleton columns={gridColumns} onRetry={() => setAttempt((n) => n + 1)} />
      ) : failed && interrupted ? (
        <InterruptedState framed what="research" onRetry={() => setAttempt((n) => n + 1)} />
      ) : failed ? (
        <EmptyState
          framed
          tone="error"
          icon="fa-triangle-exclamation"
          title="We couldn't load research"
          message={failed}
          action={
            <button type="button" onClick={() => setAttempt((n) => n + 1)} className={cn(PILL_SECONDARY, FOCUS_RING)}>
              Try again
            </button>
          }
        />
      ) : shownRecords.length === 0 ? (
        narrowed ? (
          <EmptyState
            framed
            icon="fa-filter-circle-xmark"
            title="No research matches these filters"
            message="Try removing a filter or searching for something else."
            action={
              <div className="flex flex-wrap items-center justify-center gap-2">
                <button type="button" onClick={clearFilters} className={cn(PILL_SECONDARY, FOCUS_RING)}>
                  Clear filters
                </button>
                {/* A question already has its own line above; one offer is enough. */}
                {activeQuery && !suggestAsk && (
                  <Link to={ASK_PATH} state={askHandoffState(activeQuery)} className={cn(PILL_SECONDARY, FOCUS_RING)}>
                    Ask IRIS instead
                  </Link>
                )}
              </div>
            }
          />
        ) : (
          <EmptyState
            framed
            icon="fa-book-open"
            title="Nothing has been published yet."
            message="Research appears here once it has been reviewed and published."
            action={
              canPublish ? (
                <button type="button" onClick={openPublish} className={cn(PILL_PRIMARY, FOCUS_RING)}>
                  Publish
                </button>
              ) : undefined
            }
          />
        )
      ) : (
        <>
          <div className={cn("grid", columns === 1 ? "gap-3" : "gap-4", gridColumns)}>
            {shownRecords.map((record) => (
              <DiscoverResultCard
                key={record.id}
                record={record}
                reason={record.reason}
                row={columns === 1}
                searchHighlight={activeQuery}
                onCite={() => setCiteRecord(record)}
                onNotInterested={feed === "for_you" ? () => notInterested(record as ForYouItem) : undefined}
              />
            ))}
          </div>

          {(shownRemaining > 0 || loadMoreFailed) && (
            <div className="flex flex-col items-center gap-2 mt-8">
              {loadMoreFailed && (
                <p role="alert" className="text-small text-ink-quiet">
                  {loadMoreFailed}
                </p>
              )}
              <button type="button" onClick={loadMore} disabled={loadingMore} className={cn(PILL_SECONDARY, FOCUS_RING)}>
                {loadingMore && <Spinner size="sm" />}
                {loadingMore ? "Loading…" : loadMoreFailed ? "Try again" : `Load more (${shownRemaining} left)`}
              </button>
            </div>
          )}
        </>
      )}
      </div>
      </>
      )}
    </>
  );

  return (
    // AppShell's frame sets Discover's margin and width, the same as every
    // other page's (IR-1353); it used to draw its own, with the padding inside
    // the cap, so its content sat 28px in from everyone else's on a wide window.
    <>
      <div ref={searchBox} id={TOUR_TARGETS.discover.search}>
        <DiscoverSearchComposer value={searchInput} onChange={setSearchInput} />
      </div>

      <div className="mt-4 flex flex-wrap items-baseline gap-x-4 gap-y-0.5">
        <h1 id={TOUR_TARGETS.discover.heading} className="font-display font-semibold text-title sm:text-display text-ink">Discover</h1>
        <p className="text-body text-ink-quiet">Research, projects and reference papers in IRIS.</p>
      </div>

      <DiscoverTabs
        tabs={[
          { id: "research", label: "Research", content: research },
          ...(hasProposals ? [{
            id: "proposals",
            label: "Proposals",
            content: <DiscoverProposals query={activeQuery} areas={classifications} onClearSearch={() => setSearchInput("")} />,
          }] : []),
        ]}
        active={tab}
        onSelect={setTab}
      />

      <PaperCiteModal record={citeRecord} isOpen={Boolean(citeRecord)} onClose={() => setCiteRecord(null)} />
      {tour}
    </>
  );
}

/** Placeholder cards in the grid's own shape, announced once as loading. */
function ResultsSkeleton({ columns, onRetry }: { columns: string; onRetry: () => void }) {
  return (
    <LoadingRegion label="Loading research…" onRetry={onRetry} className={cn("grid gap-4", columns)}>
      {Array.from({ length: 4 }, (_, i) => (
        <div key={i} className="bg-surface rounded-card border border-divider/70 p-card-compact md:p-card">
          <SkeletonBlock className="h-3 w-1/3" />
          <SkeletonBlock className="mt-3 h-5 w-5/6" />
          <SkeletonBlock className="mt-2 h-5 w-2/3" />
          <SkeletonBlock className="mt-4 h-3 w-full" />
          <SkeletonBlock className="mt-2 h-3 w-11/12" />
        </div>
      ))}
    </LoadingRegion>
  );
}
