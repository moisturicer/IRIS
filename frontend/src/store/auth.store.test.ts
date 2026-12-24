/**
 * The logout-during-in-flight-refresh race (IR-159): without `sessionEpoch`, the refresh's `setTokens` would
 * quietly sign the browser back in after `logout()`.
 */
export {}; // every import below is dynamic, so this file needs its own module marker

// Minimal storage stubs so auth.store.ts's imports don't throw.

function makeStorage(): Storage {
  const data = new Map<string, string>();
  return {
    getItem: (k) => data.get(k) ?? null,
    setItem: (k, v) => void data.set(k, v),
    removeItem: (k) => void data.delete(k),
    clear: () => data.clear(),
    key: () => null,
    get length() {
      return data.size;
    },
  } as Storage;
}

const g = globalThis as unknown as { sessionStorage?: Storage; localStorage?: Storage };
g.sessionStorage ??= makeStorage();
g.localStorage ??= makeStorage();

const { useAuthStore } = await import("./auth.store");
const { refreshOnce, __resetRefreshState } = await import("../lib/tokenRefresh");

import { beforeEach, test } from "vitest";

// Without this the cases leak refresh state into each other.
beforeEach(() => {
  __resetRefreshState();
});

function assertEqual<T>(actual: T, expected: T, what: string) {
  if (actual !== expected) {
    throw new Error(`${what}: expected ${String(expected)}, got ${String(actual)}`);
  }
}

test("logout bumps sessionEpoch even while a refresh is in flight", async () => {
  const epochBefore = useAuthStore.getState().sessionEpoch;

  let release!: (v: { access: string; remembered: boolean }) => void;
  const pending = refreshOnce(
    () => new Promise((resolve) => { release = resolve; })
  );

  // The request that started `pending` would have captured `epochBefore` right
  // here, exactly as client.ts does, before its `await` below settles.
  useAuthStore.getState().logout();

  release({ access: "resolved-after-logout", remembered: false });
  await pending;

  const epochAfter = useAuthStore.getState().sessionEpoch;
  if (epochAfter === epochBefore) {
    throw new Error(
      "sessionEpoch did not change across logout -- a refresh that resolves " +
      "after this point would be indistinguishable from one started by the " +
      "current session, and client.ts would wrongly call setTokens with it"
    );
  }

  // What client.ts's interceptor checks after the `await` above returns.
  assertEqual(
    useAuthStore.getState().sessionEpoch !== epochBefore,
    true,
    "interceptor's stale-refresh check must trip for a pre-logout epoch"
  );
});

test("a refresh started after logout is not flagged stale", async () => {
  useAuthStore.getState().logout();
  const epochBefore = useAuthStore.getState().sessionEpoch;

  let release!: (v: { access: string; remembered: boolean }) => void;
  const pending = refreshOnce(
    () => new Promise((resolve) => { release = resolve; })
  );
  release({ access: "fresh-session-token", remembered: false });
  await pending;

  assertEqual(
    useAuthStore.getState().sessionEpoch === epochBefore,
    true,
    "a refresh with no logout in between must not be treated as stale"
  );
});

test("clearTokens bumps sessionEpoch the same way logout does", async () => {
  const epochBefore = useAuthStore.getState().sessionEpoch;
  useAuthStore.getState().clearTokens();
  assertEqual(
    useAuthStore.getState().sessionEpoch !== epochBefore,
    true,
    "clearTokens shares logout's clearing path and must share this guard too"
  );
});

