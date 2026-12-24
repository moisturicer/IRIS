import { create } from "zustand";

import { isRequestTimeout } from "@/api/requestPolicy";
import { libraryApi, type ReadingHistoryEntry } from "@/api/library";
import type { RecordListItem } from "@/types/records";

import { useAuthStore } from "./auth.store";

/**
 * The reader's reading history (IR-756, ADR-044). It lives on the account and only the reader sees it.
 *
 * - Cleared on every session change and fenced by epoch, so the next person on a shared PC sees nothing.
 * - While paused the paper view sends no visit, asking the setting on each paper so a resume elsewhere is
 *   seen; the server refuses to record anyway.
 *
 * Nothing here touches `localStorage`.
 */

export interface HistoryItem {
  recordId:  number;
  /** False when the reader can no longer read the Record. */
  available: boolean;
  viewedAt:  string | null;
  record?:   RecordListItem;
}

type LoadState = "idle" | "loading" | "ready" | "error";

interface HistoryState {
  epoch:       number;
  load:        LoadState;
  /** `load` is `error` because the read timed out (IR-906). */
  interrupted: boolean;
  items:       HistoryItem[];
  /** The account's setting; `null` until it has been read this session. */
  keepHistory: boolean | null;
  failure:     string | null;
  /** Read the history and the setting again (My Library does on every visit). */
  refresh:        () => Promise<void>;
  /** Called by the paper view once a Record has loaded. Never throws. */
  recordVisit:    (recordId: number) => Promise<void>;
  /** Remove the chosen papers from the history (IR-1331); false when nothing was removed. */
  remove:         (recordIds: number[]) => Promise<boolean>;
  setKeepHistory: (keep: boolean) => Promise<boolean>;
  dismissFailure: () => void;
}

const empty = () => ({
  load: "idle" as LoadState, interrupted: false, items: [] as HistoryItem[], keepHistory: null, failure: null,
});

function toItem(entry: ReadingHistoryEntry): HistoryItem {
  if (!entry.available) return { recordId: entry.record_id, available: false, viewedAt: null };
  return { recordId: entry.record_id, available: true, viewedAt: entry.viewed_at, record: entry.record };
}

const currentEpoch = () => useAuthStore.getState().sessionEpoch;

export const useHistoryStore = create<HistoryState>()((set, get) => ({
  epoch: currentEpoch(),
  ...empty(),

  refresh: async () => {
    if (!useAuthStore.getState().isAuthenticated) return;
    const epoch = currentEpoch();
    set({ load: "loading", interrupted: false, epoch });
    try {
      const [history, preferences] = await Promise.all([libraryApi.history(), libraryApi.preferences()]);
      if (currentEpoch() !== epoch) return;
      set({
        items: (history.data.results ?? []).map(toItem),
        keepHistory: typeof preferences.data?.keep_history === "boolean" ? preferences.data.keep_history : null,
        load: "ready",
      });
    } catch (error) {
      if (currentEpoch() !== epoch) return;
      set({ load: "error", interrupted: isRequestTimeout(error) });
    }
  },

  recordVisit: async (recordId) => {
    if (!useAuthStore.getState().isAuthenticated) return;
    const epoch = currentEpoch();
    try {
      // Only "kept" is trusted from earlier: a pause is asked again on every paper, or a resume elsewhere would
      // never be seen. A stale "kept" is harmless.
      let keep = get().keepHistory;
      if (keep !== true) {
        const { data } = await libraryApi.preferences();
        if (currentEpoch() !== epoch) return;
        keep = data?.keep_history !== false;
        set({ keepHistory: keep });
      }
      if (!keep) return;
      await libraryApi.visit(recordId);
    } catch {
      /* A missed entry costs nothing; reading the paper must never fail for it. */
    }
  },

  remove: async (recordIds) => {
    if (recordIds.length === 0) return true;
    const epoch = currentEpoch();
    const previous = get().items;
    const gone = new Set(recordIds);
    set({ items: previous.filter((i) => !gone.has(i.recordId)), failure: null });
    try {
      await libraryApi.removeHistory(recordIds);
      return true;
    } catch {
      if (currentEpoch() !== epoch) return false;
      set({ items: previous, failure: "Could not clear your history. Nothing was removed; try again." });
      return false;
    }
  },

  setKeepHistory: async (keep) => {
    const epoch = currentEpoch();
    const previous = get().keepHistory;
    set({ keepHistory: keep, failure: null });
    try {
      await libraryApi.updatePreferences({ keep_history: keep });
      return true;
    } catch {
      if (currentEpoch() !== epoch) return false;
      set({
        keepHistory: previous,
        failure: keep
          ? "Could not turn history back on. Nothing was changed; try again."
          : "Could not pause your history. Nothing was changed; try again.",
      });
      return false;
    }
  },

  dismissFailure: () => set({ failure: null }),
}));

/** A new session starts with no history and an unread setting (the IR-746 pattern). */
useAuthStore.subscribe((state, previous) => {
  if (state.sessionEpoch !== previous.sessionEpoch) {
    useHistoryStore.setState({ epoch: state.sessionEpoch, ...empty() });
  }
});
