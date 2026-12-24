/**
 * Tests the refresh gate (IR-159). A second concurrent refresh presents a token the first has already
 * blacklisted and logs the user out; clicking around will not surface it.
 */
import { refreshOnce, withRefreshLock, __resetRefreshState, type RefreshedTokens } from "./tokenRefresh";
import { afterEach, beforeEach, describe, test, vi } from "vitest";

// Without this the cases leak refresh state into each other.
beforeEach(() => {
  __resetRefreshState();
});


function assertEqual<T>(actual: T, expected: T, what: string) {
  if (actual !== expected) {
    throw new Error(`${what}: expected ${String(expected)}, got ${String(actual)}`);
  }
}

function assertSame(a: RefreshedTokens, b: RefreshedTokens, what: string) {
  if (a !== b && (a.access !== b.access || a.remembered !== b.remembered)) {
    throw new Error(`${what}: ${JSON.stringify(a)} !== ${JSON.stringify(b)}`);
  }
}

async function assertRejects(p: Promise<unknown>, match: string, what: string) {
  try {
    await p;
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    if (!message.includes(match)) {
      throw new Error(`${what}: rejected with "${message}", expected to include "${match}"`);
    }
    return;
  }
  throw new Error(`${what}: resolved, expected a rejection`);
}

/** A refresh that resolves only when we say so, and counts its invocations. */
function deferredRefresh() {
  let calls = 0;
  let release!: (value: RefreshedTokens) => void;
  let fail!: (reason: Error) => void;
  const fn = () => {
    calls += 1;
    return new Promise<RefreshedTokens>((resolve, reject) => {
      release = resolve;
      fail = reject;
    });
  };
  return {
    fn,
    get calls() {
      return calls;
    },
    release: (v: RefreshedTokens) => release(v),
    fail: (e: Error) => fail(e),
  };
}

test("concurrent callers share one in-flight refresh", async () => {
  const r = deferredRefresh();

  const a = refreshOnce(r.fn);
  const b = refreshOnce(r.fn);
  const c = refreshOnce(r.fn);

  assertEqual(r.calls, 1, "refresh call count while three callers waited");

  r.release({ access: "new-access", remembered: false });
  const [ra, rb, rc] = await Promise.all([a, b, c]);

  assertEqual(ra.access, "new-access", "first caller's access token");
  assertSame(ra, rb, "second caller got a different result");
  assertSame(rb, rc, "third caller got a different result");
});

test("a later refresh starts fresh once the first has settled", async () => {
  const first = deferredRefresh();
  const p = refreshOnce(first.fn);
  first.release({ access: "one", remembered: false });
  await p;

  const second = deferredRefresh();
  const q = refreshOnce(second.fn);
  second.release({ access: "two", remembered: false });

  assertEqual((await q).access, "two", "in-flight promise was not cleared after settling");
  assertEqual(second.calls, 1, "second refresh call count");
});

test("a rejected refresh reaches every waiter", async () => {
  const r = deferredRefresh();
  const a = refreshOnce(r.fn);
  const b = refreshOnce(r.fn);

  r.fail(new Error("token blacklisted"));

  await assertRejects(a, "token blacklisted", "first waiter");
  await assertRejects(b, "token blacklisted", "second waiter");
  assertEqual(r.calls, 1, "a failure must not fan out into several refresh attempts");
});

test("the gate reopens after a failure so a fresh login can refresh again", async () => {
  const failing = deferredRefresh();
  const a = refreshOnce(failing.fn);
  failing.fail(new Error("nope"));
  await assertRejects(a, "nope", "the failing attempt");

  const ok = deferredRefresh();
  const b = refreshOnce(ok.fn);
  ok.release({ access: "recovered", remembered: false });

  assertEqual((await b).access, "recovered", "the gate stayed shut after a failure");
});

// ADR-072 decision 6: tabs take turns.

describe("withRefreshLock", () => {
  afterEach(() => vi.unstubAllGlobals());

  test("refreshes inside the browser-wide iris-refresh lock, one tab at a time", async () => {
    // A LockManager that grants one holder at a time, like the browser's.
    let tail: Promise<unknown> = Promise.resolve();
    const names: string[] = [];
    const locks = {
      request: (name: string, cb: () => Promise<unknown>) => {
        names.push(name);
        const run = tail.then(cb);
        tail = run.catch(() => {});
        return run;
      },
    };
    vi.stubGlobal("navigator", { ...globalThis.navigator, locks });

    const order: string[] = [];
    const first = deferredRefresh();
    const a = withRefreshLock(async () => { order.push("a starts"); const t = await first.fn(); order.push("a ends"); return t; });
    const b = withRefreshLock(async () => { order.push("b starts"); return { access: "b", remembered: false }; });

    await Promise.resolve();
    first.release({ access: "a", remembered: false });
    await Promise.all([a, b]);

    assertEqual(names.join(","), "iris-refresh,iris-refresh", "lock names");
    assertEqual(order.join(" | "), "a starts | a ends | b starts", "the second refresh waited for the first");
  });

  test("runs the refresh unguarded where the Web Locks API is missing", async () => {
    vi.stubGlobal("navigator", { ...globalThis.navigator, locks: undefined });
    const result = await withRefreshLock(async () => ({ access: "x", remembered: true }));
    assertEqual(result.access, "x", "the refresh ran");
  });
});
