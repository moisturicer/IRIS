import { useCallback, useEffect, useRef } from "react";

/** Bursts of reasons to reload within this window reload once (ADR-073 decision 8). */
export const REFRESH_COALESCE_MS = 500;

/** Runs `reload` once after the last call; `cancel` drops it. Both stable; dropped on unmount. */
export function useCoalescedReload(reload: () => void): { schedule: () => void; cancel: () => void } {
  const reloadRef = useRef(reload);
  reloadRef.current = reload;
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  const cancel = useCallback(() => {
    if (timer.current) clearTimeout(timer.current);
    timer.current = undefined;
  }, []);
  const schedule = useCallback(() => {
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => { timer.current = undefined; reloadRef.current(); }, REFRESH_COALESCE_MS);
  }, []);
  useEffect(() => cancel, [cancel]);

  return { schedule, cancel };
}

export function useTabShown(onShown: () => void, enabled = true): void {
  const onShownRef = useRef(onShown);
  onShownRef.current = onShown;

  useEffect(() => {
    if (!enabled) return;
    const handler = () => { if (document.visibilityState === "visible") onShownRef.current(); };
    window.addEventListener("focus", handler);
    document.addEventListener("visibilitychange", handler);
    return () => {
      window.removeEventListener("focus", handler);
      document.removeEventListener("visibilitychange", handler);
    };
  }, [enabled]);
}

/**
 * Refetch when the tab is shown, never on a live hint (ADR-073), for pages that change on almost every act.
 * `reload` should be quiet: no spinner, filters, page and scroll stay.
 */
export function useFocusRefresh(reload: () => void, enabled = true): void {
  const { schedule, cancel } = useCoalescedReload(reload);
  useTabShown(schedule, enabled);
  useEffect(() => { if (!enabled) cancel(); }, [enabled, cancel]);
}
