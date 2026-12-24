import { create } from "zustand";

import { unilinkApi } from "@/api/unilink";

import { useAuthStore } from "./auth.store";

/**
 * Whether this IRIS has UniLink switched on (IR-1458). The server has no flag
 * to read: its routes answer 404 while it is off (ADR-082 §14), so the first
 * read of your own submissions is the answer. Asked once per session, and
 * again only after a failure that says nothing either way.
 */
export type UniLinkAvailability = "unknown" | "checking" | "on" | "off" | "failed";

interface UniLinkState {
  availability: UniLinkAvailability;
  check: () => Promise<void>;
}

const session = () => useAuthStore.getState().sessionEpoch;

export const useUniLinkStore = create<UniLinkState>()((set, get) => ({
  availability: "unknown",

  check: async () => {
    const { availability } = get();
    if (availability !== "unknown" && availability !== "failed") return;
    const asked = session();
    set({ availability: "checking" });
    let answer: UniLinkAvailability;
    try {
      const { data } = await unilinkApi.list();
      answer = Array.isArray(data.results) ? "on" : "failed";
    } catch (err) {
      const status = (err as { response?: { status?: number } } | null)?.response?.status;
      answer = status === 404 ? "off" : "failed";
    }
    if (session() === asked) set({ availability: answer });
  },
}));

useAuthStore.subscribe((state, previous) => {
  if (state.sessionEpoch !== previous.sessionEpoch) useUniLinkStore.setState({ availability: "unknown" });
});
