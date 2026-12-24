/**
 * NFR-S2: the interface's half of the 30-minute inactivity rule (IR-166). The server decides when a session
 * is idle (`apps/accounts/sessions.py`) but can't tell a click from a poll, so every request carries
 * `X-IRIS-Idle-Seconds`. Only pointer, key, wheel and touch count: the page can cause `scroll` and `focus`
 * itself. Keep `IDLE_TIMEOUT_MS` equal to the server's `SESSION_IDLE_TIMEOUT_MINUTES`.
 */

export const IDLE_HEADER = "X-IRIS-Idle-Seconds";
export const IDLE_TIMEOUT_MS = 30 * 60 * 1000;

const INPUT_EVENTS = ["pointerdown", "keydown", "wheel", "touchstart"] as const;
export const HEARTBEAT_MS = 5 * 60 * 1000;
const CHECK_EVERY_MS = 30_000;

let lastInteraction = Date.now();
let lastReported = Date.now();

function markActive(): void {
  lastInteraction = Date.now();
}

/** Whole seconds since the user's last interaction. */
export function idleSeconds(): number {
  return Math.max(0, Math.floor((Date.now() - lastInteraction) / 1000));
}

export function trackActivity(target: Window = window): () => void {
  for (const type of INPUT_EVENTS) target.addEventListener(type, markActive, { passive: true, capture: true });
  return () => {
    for (const type of INPUT_EVENTS) target.removeEventListener(type, markActive, { capture: true });
  };
}

/** The interceptor calls this as each request leaves, carrying the idle header. */
export function markReported(): void {
  lastReported = Date.now();
}

/** Ping while there is unreported input, or someone reading a page that sends nothing is signed out mid-read. */
export function startHeartbeat(ping: () => void): () => void {
  const timer = setInterval(() => {
    if (lastInteraction > lastReported) ping();
  }, HEARTBEAT_MS);
  return () => clearInterval(timer);
}

export function startIdleWatch(onIdle: () => void): () => void {
  const timer = setInterval(() => {
    if (Date.now() - lastInteraction >= IDLE_TIMEOUT_MS) {
      clearInterval(timer);
      onIdle();
    }
  }, CHECK_EVERY_MS);
  return () => clearInterval(timer);
}

/** Test seam: the next test starts as if the page just loaded. */
export function __resetActivity(): void {
  lastInteraction = Date.now();
  lastReported = lastInteraction;
}
