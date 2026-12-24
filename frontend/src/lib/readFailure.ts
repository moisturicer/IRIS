import { isRequestTimeout } from "@/api/requestPolicy";

import { errorDetail } from "./errorDetail";

/**
 * What a failed read means to the reader (IR-906). `unavailable` covers 403 and 404 alike: IRIS never says
 * which (IR-153), so this screen must not either. `interrupted` offers only Retry (IR-914, ADR-061).
 */
export type ReadFailureKind = "interrupted" | "unavailable" | "failed";

export function readFailureKind(err: unknown): ReadFailureKind {
  if (isRequestTimeout(err)) return "interrupted";
  const status = (err as { response?: { status?: number } } | null)?.response?.status;
  return status === 403 || status === 404 ? "unavailable" : "failed";
}

/**
 * Who failed (IR-1078). `offline`: the browser says so. `slow`: a timeout or 5xx, IRIS's side, so don't
 * blame the reader's connection. `unreached`: nothing answered. `rejected`: a 4xx with IRIS's reason.
 */
export type FailureCause = "offline" | "slow" | "unreached" | "rejected";

/** The one place the words for "your connection" live. */
export const OFFLINE_MESSAGE = "Check your connection and try again.";
export const SLOW_MESSAGE = "IRIS took too long to answer. Try again.";
export const UNREACHED_MESSAGE = "We couldn't reach IRIS. Try again.";
export const REFUSED_MESSAGE = "IRIS couldn't complete that. Try again.";

export function failureCause(err: unknown): FailureCause {
  const status = (err as { response?: { status?: number } } | null)?.response?.status;
  if (typeof status === "number") return status >= 400 && status < 500 ? "rejected" : "slow";
  // `onLine` is trusted only when it says offline. A timeout is read first: IRIS is slow, not the connection.
  if (typeof navigator !== "undefined" && navigator.onLine === false) return "offline";
  return isRequestTimeout(err) ? "slow" : "unreached";
}

interface FailureMessageOptions {
  /** What was being done, in the reader's words, put in front: "The notice didn't load." */
  lead?: string;
  /** Said for a 4xx that carries no reason of its own. */
  rejected?: string;
  /** Said when nothing answered: a write that may not have arrived says so here. */
  unreached?: string;
}

/** The one place a failed request gets its sentence; no screen writes its own. */
export function failureMessage(err?: unknown, options: FailureMessageOptions = {}): string {
  const cause = failureCause(err);
  const body = cause === "offline"
    ? OFFLINE_MESSAGE
    : cause === "slow"
      ? SLOW_MESSAGE
      : cause === "unreached"
        ? options.unreached ?? UNREACHED_MESSAGE
        : errorDetail(err, options.rejected ?? REFUSED_MESSAGE);
  return options.lead ? `${options.lead} ${body}` : body;
}

/** For a wait with no read to repeat. Here so tests can stand in for it. */
export function reloadPage(): void {
  window.location.reload();
}
