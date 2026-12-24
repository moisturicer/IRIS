/**
 * One refresh at a time (IR-159). Rotation blacklists the token presented, so two requests that 401
 * together and refresh separately log the user out. Later callers wait on the same promise.
 */

export interface RefreshedTokens {
  access: string;
  /** Whether the session was kept with "Keep me signed in" (ADR-072). */
  remembered: boolean;
}

/** Refresh and logout read the cookie, so they say they come from IRIS itself (ADR-072 decision 5). */
export const FIRST_PARTY = { "X-IRIS-Auth": "1" } as const;

/**
 * Runs `fn` under a browser-wide lock (ADR-072 decision 6): tabs share the refresh cookie, so two
 * refreshing at once would sign the slower one out. Unguarded where Web Locks is missing.
 */
export async function withRefreshLock<T>(fn: () => Promise<T>): Promise<T> {
  const locks = globalThis.navigator?.locks;
  if (!locks) return fn();
  return await locks.request("iris-refresh", fn);
}

export type RefreshFn = () => Promise<RefreshedTokens>;

let inFlight: Promise<RefreshedTokens> | null = null;

/**
 * Run `doRefresh`, or join the one running. The gate reopens even after a failure, or a new login could
 * never refresh; the caller guards against retry loops.
 */
export function refreshOnce(doRefresh: RefreshFn): Promise<RefreshedTokens> {
  if (!inFlight) {
    inFlight = doRefresh().finally(() => {
      inFlight = null;
    });
  }
  return inFlight;
}

/** True while a refresh is in flight. Exposed for diagnostics, not control flow. */
export function isRefreshing(): boolean {
  return inFlight !== null;
}

/** Used by tests, and on logout so the old session's refresh cannot resolve into the next one. */
export function __resetRefreshState(): void {
  inFlight = null;
}
