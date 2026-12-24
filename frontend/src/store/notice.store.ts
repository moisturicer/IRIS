import { create } from "zustand";

/**
 * Whether the person must answer the data notice before anything else (ADR-054 decision 3, IR-790). Set by
 * a refused request (`api/client.ts`) and by `hydrateAuth`; cleared by answering or signing out.
 */
interface NoticeState {
  required: boolean;
  require: () => void;
  clear: () => void;
}

export const useNoticeStore = create<NoticeState>()((set) => ({
  required: false,
  require: () => set({ required: true }),
  clear: () => set({ required: false }),
}));
