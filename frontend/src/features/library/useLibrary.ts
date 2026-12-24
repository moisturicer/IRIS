import { useCallback, useEffect } from "react";

import { useAuthStore } from "@/store/auth.store";
import { useHistoryStore } from "@/store/history.store";
import { useLibraryStore } from "@/store/library.store";

/**
 * Keyed on the session, so reload, sign-in and account switch each load the right saves; the store drops
 * answers for an older session.
 */
export function useLibrary() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const sessionEpoch = useAuthStore((s) => s.sessionEpoch);
  const load = useLibraryStore((s) => s.load);
  const interrupted = useLibraryStore((s) => s.interrupted);
  const ensureLoaded = useLibraryStore((s) => s.ensureLoaded);

  useEffect(() => {
    if (isAuthenticated) void ensureLoaded();
  }, [isAuthenticated, sessionEpoch, ensureLoaded]);

  const retry = useCallback(() => void ensureLoaded(true), [ensureLoaded]);
  return { load, interrupted, retry };
}

/** Re-read on each mount, so a paper opened on another device is there. */
export function useReadingHistory() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const sessionEpoch = useAuthStore((s) => s.sessionEpoch);
  const refresh = useHistoryStore((s) => s.refresh);

  useEffect(() => {
    if (isAuthenticated) void refresh();
  }, [isAuthenticated, sessionEpoch, refresh]);
}
