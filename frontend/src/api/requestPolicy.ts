/**
 * How long `apiClient` waits, and what it does when a request never answers (IR-914, ADR-061).
 *
 * **Values are proposed, not approved.** ADR-061 is `Proposed`; they live only here.
 *
 * **Retry rule.** `apiClient` never retries on its own, except that a 401 is answered by one token
 * refresh and one replay (the server refused it, so nothing ran). A timed-out write may have been applied,
 * so it is never sent again without a person asking; a read only by the reader's Retry (`useApiRead`).
 */
import type { AxiosError } from "axios";

export const DEFAULT_TIMEOUT_MS = 30_000;

/** Bounded by the size of the file, not the server. */
export const TRANSFER_TIMEOUT_MS = 300_000;

/**
 * A request that got no answer within its timeout. The UI shows it as the
 * "interrupted" state with a Retry, never as a server refusal: nothing is known
 * about whether the server acted.
 */
export class RequestTimeoutError extends Error {
  readonly timeoutMs: number;
  readonly method: string | undefined;
  readonly url: string | undefined;
  readonly cause: unknown;

  constructor(timeoutMs: number, method?: string, url?: string, cause?: unknown) {
    super(`The request did not finish within ${timeoutMs / 1000} seconds.`);
    this.name = "RequestTimeoutError";
    this.timeoutMs = timeoutMs;
    this.method = method;
    this.url = url;
    this.cause = cause;
  }
}

export function isRequestTimeout(err: unknown): err is RequestTimeoutError {
  return err instanceof RequestTimeoutError;
}

export function asTimeoutError(error: AxiosError): RequestTimeoutError | null {
  // `code` alone, so this module (imported by every screen that reads) loads no
  // axios at run time; only `client.ts` needs it.
  if (error?.code !== "ETIMEDOUT") return null;
  return new RequestTimeoutError(
    error.config?.timeout ?? DEFAULT_TIMEOUT_MS,
    error.config?.method?.toLowerCase(),
    error.config?.url,
    error,
  );
}

/** A call that carries a file in either direction gets the longer timeout. */
export function isTransfer(config: { responseType?: string; data?: unknown }): boolean {
  return config.responseType === "blob" || config.data instanceof FormData;
}
