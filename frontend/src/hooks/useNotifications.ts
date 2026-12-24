import { useEffect, useState } from "react";
import { useNotificationsStore } from "@/store/notifications.store";
import { notificationsApi } from "@/api/notifications";
import { useAuthStore } from "@/store/auth.store";
import { useLiveRefresh } from "./useLiveRefresh";

/**
 * Fetches unread notifications into the shared store once per session. Call it from `AppShell` only, or
 * each bell fetches again (IR-370). Keyed on `sessionEpoch` too, so switching accounts refetches.
 */
export function useUnreadNotificationsFetch() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const sessionEpoch = useAuthStore((s) => s.sessionEpoch);
  const setItems = useNotificationsStore((s) => s.setItems);
  const [tick, setTick] = useState(0);
  useLiveRefresh(["notifications"], () => setTick((t) => t + 1), isAuthenticated);

  useEffect(() => {
    if (!isAuthenticated) return;
    // A request sent before sign-out can answer after the next sign-in; never write it then (IR-746).
    notificationsApi
      .list(true)
      .then(({ data }) => {
        if (useAuthStore.getState().sessionEpoch !== sessionEpoch) return;
        setItems(data.results, data.count);
      })
      .catch(() => {
        /* The store was emptied at sign-out, so a failure shows nothing of anyone else's. */
      });
  }, [isAuthenticated, sessionEpoch, setItems, tick]);
}
