import { create } from "zustand";

import type { TourKey } from "./tourKeys";

/**
 * One tour at a time. `marked` remembers this session's seen tours even if the server never heard, so a
 * failed request can't replay a tour on every navigation.
 */
interface TourSession {
  active: TourKey | null;
  marked: ReadonlySet<TourKey>;
  start: (key: TourKey) => boolean;
  stop: (key: TourKey) => void;
  mark: (key: TourKey) => void;
  /** Tests only. */
  reset: () => void;
}

export const useTourSession = create<TourSession>((set, get) => ({
  active: null,
  marked: new Set(),
  start: (key) => {
    if (get().active !== null) return false;
    set({ active: key });
    return true;
  },
  stop: (key) => {
    if (get().active === key) set({ active: null });
  },
  mark: (key) => {
    if (get().marked.has(key)) return;
    set({ marked: new Set([...get().marked, key]) });
  },
  reset: () => set({ active: null, marked: new Set() }),
}));
