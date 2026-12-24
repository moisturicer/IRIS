/**
 * What a failed sign-in means (IR-536). **Only the server can say the password was wrong** (a 401 or its
 * "Invalid credentials." detail); anything that never reached a working server is "unreachable". Order
 * matters: a 5xx is unreachable even with a detail, since a failing server judged nothing.
 */

import { errorDetail } from "@/lib/errorDetail";

/** Only the server knows when its own lock lifts, so `unlockAt` is what it sent. RDCO's lock has none. */
export type AccountLock =
  | { by: "attempts"; unlockAt: number | null }
  | { by: "admin" };

export type LoginFailure =
  | { kind: "credentials" }
  | { kind: "unverified" }
  | { kind: "locked"; lock: AccountLock }
  | { kind: "unreachable" }
  | { kind: "throttled"; message: string }
  | { kind: "other"; detail: string };

const INVALID_CREDENTIALS_DETAIL = "Invalid credentials.";

interface FailedRequest {
  response?: { status?: number; data?: unknown };
}

function jsonField(data: unknown, field: string): string | null {
  if (typeof data !== "object" || data === null) return null;
  const value = (data as Record<string, unknown>)[field];
  return typeof value === "string" && value.trim() ? value : null;
}

function jsonDetail(data: unknown): string | null {
  return jsonField(data, "detail");
}

export function classifyLoginFailure(error: unknown): LoginFailure {
  const response = (error as FailedRequest | null)?.response;
  if (!response?.status) return { kind: "unreachable" };

  const { status } = response;
  if (status >= 500) return { kind: "unreachable" };

  // The server names its lock (IR-555), and that is read before any wording.
  const code = jsonField(response.data, "code");
  if (status === 429 && code === "too_many_attempts") {
    const unlockAt = Date.parse(jsonField(response.data, "unlock_at") ?? "");
    return { kind: "locked", lock: { by: "attempts", unlockAt: Number.isNaN(unlockAt) ? null : unlockAt } };
  }
  if (status === 403 && code === "locked_by_admin") return { kind: "locked", lock: { by: "admin" } };

  const detail = jsonDetail(response.data);
  if (status === 401 || detail === INVALID_CREDENTIALS_DETAIL) return { kind: "credentials" };

  // django-axes may answer with a plain-text 429 "Account locked…" with no `detail`. An older server's reply,
  // kept so it still opens the dialog; it gives no time.
  if (status === 429 && typeof response.data === "string" && /locked/i.test(response.data)) {
    return { kind: "locked", lock: { by: "attempts", unlockAt: null } };
  }

  // The rate limit judged the address, not this password (IR-661).
  if (status === 429 && detail !== null) {
    return { kind: "throttled", message: errorDetail(error, detail) };
  }

  // A reply without the server's words came from something in front of IRIS.
  if (detail === null) return { kind: "unreachable" };

  const lower = detail.toLowerCase();
  // An older server's manual lock: the only 403 that says "locked".
  if (status === 403 && lower.includes("locked")) return { kind: "locked", lock: { by: "admin" } };
  if (status === 403 && lower.includes("not verified")) return { kind: "unverified" };

  return { kind: "other", detail };
}
