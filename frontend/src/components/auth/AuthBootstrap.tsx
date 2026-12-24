import { useCallback, useEffect } from "react";
import { useAuthStore } from "@/store/auth.store";
import { Spinner } from "@/components/ui/Spinner";
import { reloadPage } from "@/lib/readFailure";
import { authApi } from "@/api/auth";
import { startHeartbeat, startIdleWatch, trackActivity } from "@/lib/activity";
import { redirectToLoginSessionExpired } from "@/lib/authSession";
import { restartLive, startLive, stopLive } from "@/lib/live";
import { useLiveRefresh } from "@/hooks/useLiveRefresh";
import { refreshSession } from "@/api/client";

/**
 * Restores the session before the router evaluates protected routes, so a hard refresh shows 403
 * instead of bouncing to login. Also the interface's half of the 30-minute inactivity rule (IR-166).
 */
const LIVE_DEPS = { token: () => useAuthStore.getState().accessToken, refresh: refreshSession };

export function AuthBootstrap({ children }: { children: React.ReactNode }) {
  const authReady       = useAuthStore((s) => s.authReady);
  const hydrateAuth     = useAuthStore((s) => s.hydrateAuth);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const remembered      = useAuthStore((s) => s.remembered);

  useEffect(() => {
    void hydrateAuth();
  }, [hydrateAuth]);

  useEffect(() => trackActivity(window), []);

  useEffect(() => {
    if (!isAuthenticated) return;
    // "Keep me signed in" (ADR-072): the server doesn't end a remembered
    // session for idleness, so neither does the browser.
    const unwatch = remembered ? () => {} : startIdleWatch(() => {
      useAuthStore.getState().logout();
      redirectToLoginSessionExpired();
    });
    // The server judges idleness from the activity requests have reported, so
    // reading a page that sends nothing still has to be heard. A 401 here is
    // handled by the client's interceptor like any other.
    const stopHeartbeat = startHeartbeat(() => { void authApi.me().catch(() => {}); });
    return () => { unwatch(); stopHeartbeat(); };
  }, [isAuthenticated, remembered]);

  // Live updates (ADR-073): one hint stream per tab while signed in, opened
  // with the current access token and refreshed through the one refresh path.
  useEffect(() => {
    if (!isAuthenticated) return;
    startLive(LIVE_DEPS);
    return () => stopLive();
  }, [isAuthenticated]);

  // `account` hints and a shown tab re-read the account (IR-1289), so a changed role reaches the sidebar,
  // routes and the stream's role channel.
  const reloadAccount = useCallback(() => {
    authApi.me()
      .then(({ data }) => {
        const { user, updateUser } = useAuthStore.getState();
        if (!user || user.id !== data.id) return; // signed out or switched meanwhile
        updateUser(data);
        if (user.role_name !== data.role_name) restartLive(LIVE_DEPS);
      })
      .catch(() => { /* keep the account shown; the next hint or focus retries */ });
  }, []);
  useLiveRefresh(["account"], reloadAccount, isAuthenticated);

  if (!authReady) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-canvas">
        <Spinner size="lg" label="Loading IRIS" onRetry={reloadPage} />
      </div>
    );
  }

  return <>{children}</>;
}
