import { create } from "zustand";

/** What a page knows about its name that the route table can't (IR-1073), published by `usePageTitle`. */
interface PageTitleState {
  override: string | null;
  set: (title: string | null) => void;
}

export const usePageTitleStore = create<PageTitleState>((set) => ({
  override: null,
  set: (title) => set({ override: title }),
}));
