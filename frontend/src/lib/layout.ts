import { useMediaQuery } from "@/hooks/useMediaQuery";

/**
 * The sidebar's three shapes (IR-1086, spec §4.7):
 *
 * - `drawer` below 768 px: hidden, opened over the page from the phone bar.
 * - `rail` 768-1023 px: the icon rail; the full sidebar opens over the page, never squeezing it.
 * - `desktop` from 1024 px: the full sidebar, or the rail if the reader chose it.
 *
 * The queries below must match Tailwind's `md` and `lg`.
 */
export const PHONE_QUERY = "(max-width: 767.98px)";
const TABLET_QUERY = "(min-width: 768px) and (max-width: 1023.98px)";

export type SidebarMode = "drawer" | "rail" | "desktop";

/**
 * Which shape the sidebar has at this window width. `desktop` wherever
 * `matchMedia` does not exist (jsdom).
 */
export function useSidebarMode(): SidebarMode {
  const phone = useMediaQuery(PHONE_QUERY);
  const tablet = useMediaQuery(TABLET_QUERY);
  if (phone) return "drawer";
  return tablet ? "rail" : "desktop";
}

/** On a tablet the rail is the resting state; the saved collapse preference is desktop-only. */
export function isRail(mode: SidebarMode, open: boolean, preferCollapsed: boolean): boolean {
  if (mode === "drawer") return false;
  if (mode === "rail") return !open;
  return preferCollapsed;
}
