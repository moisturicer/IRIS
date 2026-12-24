import { useEffect } from "react";
import { onLiveHint, onLiveResync } from "@/lib/live";
import { REFRESH_COALESCE_MS, useCoalescedReload, useTabShown } from "./useFocusRefresh";

export const LIVE_COALESCE_MS = REFRESH_COALESCE_MS;

/**
 * Run `reload` on a hint for one of `topics`, a stream reconnect or a shown tab (ADR-073), sharing one
 * coalescing timer. `reload` should be quiet: no spinner, no reset.
 */
export function useLiveRefresh(topics: readonly string[], reload: () => void, enabled = true): void {
  const key = topics.join("|");
  const active = enabled && Boolean(key);
  const { schedule, cancel } = useCoalescedReload(reload);
  useTabShown(schedule, active);

  useEffect(() => {
    if (!active) return;
    const wanted = new Set(key.split("|"));
    const offHint = onLiveHint((hint) => { if (hint.some((topic) => wanted.has(topic))) schedule(); });
    const offResync = onLiveResync(schedule);
    return () => {
      cancel();
      offHint();
      offResync();
    };
  }, [key, active, schedule, cancel]);
}
