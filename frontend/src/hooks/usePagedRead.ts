import { useEffect, useRef, useState, type DependencyList } from "react";

import { useApiRead, type ApiReadStatus } from "@/hooks/useApiRead";

export interface Page<T> {
  results: T[];
  next: string | null;
}

export function toPage<T>(data: { results?: T[]; next?: string | null }): Page<T> {
  return { results: data.results ?? [], next: data.next ?? null };
}

/** The first page is asked for with no `page`. */
export function pageParam(page: number): { page?: number } {
  return page > 1 ? { page } : {};
}

/** Kept with the first page they follow, so a new first page makes them ignored. */
interface LaterPages<T> {
  after: Page<T>;
  rows: T[];
  page: number;
  next: string | null;
}

export interface PagedRead<T> {
  status: ApiReadStatus;
  error: unknown;
  rows: T[];
  hasMore: boolean;
  loadingMore: boolean;
  moreError: string | null;
  loadMore: () => void;
  retry: () => void;
  refresh: () => void;
}

const MORE_FAILED = "Could not load more. Please try again.";

/**
 * A paged list (IR-1100): the first page under `useApiRead`, then "Load more" appends. A later page is
 * cancelled by the same events and ignored if its first page was replaced.
 */
export function usePagedRead<T>(
  readPage: (page: number, signal: AbortSignal) => Promise<Page<T>>,
  deps: DependencyList,
): PagedRead<T> {
  const read = useApiRead((signal) => readPage(1, signal), deps);
  const firstPage = read.data;

  const [later, setLater] = useState<LaterPages<T> | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [moreError, setMoreError] = useState<string | null>(null);
  const controller = useRef<AbortController | null>(null);
  const reading = useRef(false);

  useEffect(() => {
    reading.current = false;
    setLoadingMore(false);
    setMoreError(null);
    return () => controller.current?.abort();
  }, [firstPage]);

  const following = later && later.after === firstPage ? later : null;
  const rows = [...(firstPage?.results ?? []), ...(following?.rows ?? [])];
  const hasMore = (following ? following.next : firstPage?.next) != null;

  const loadMore = async () => {
    // The ref, not `loadingMore`: two clicks before a re-render would both see false.
    if (!firstPage || reading.current) return;
    reading.current = true;
    const page = (following?.page ?? 1) + 1;
    const own = new AbortController();
    controller.current = own;
    setLoadingMore(true);
    setMoreError(null);
    try {
      const data = await readPage(page, own.signal);
      if (own.signal.aborted) return;
      setLater({
        after: firstPage,
        rows: [...(following?.rows ?? []), ...data.results],
        page,
        next: data.next,
      });
    } catch {
      if (own.signal.aborted) return;
      setMoreError(MORE_FAILED);
    } finally {
      // An aborted read was already reset by the effect above.
      if (!own.signal.aborted) {
        reading.current = false;
        setLoadingMore(false);
      }
    }
  };

  const retry = () => {
    setMoreError(null);
    read.retry();
  };

  return {
    status: read.status,
    error: read.error,
    rows,
    hasMore,
    loadingMore,
    moreError,
    loadMore,
    retry,
    refresh: read.refresh,
  };
}
