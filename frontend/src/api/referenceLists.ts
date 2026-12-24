/**
 * Reference lists, fetched once per session (IR-1249). `once` shares one request among every caller:
 * - callers asking at the same moment share the request in flight;
 * - a failure is not kept, so the next caller asks again;
 * - each caller gets its own copy, so one screen sorting a list cannot reorder another's;
 * - sign-out forgets every list (`auth.store` logout), so another account never reads the last one's.
 *
 * A list edited in Django admin mid-session shows on the next reload.
 */
import type { AxiosResponse } from "axios";

const kept = new Map<string, Promise<AxiosResponse>>();

export function once<T>(key: string, load: () => Promise<AxiosResponse<T>>): Promise<AxiosResponse<T>> {
  let shared = kept.get(key) as Promise<AxiosResponse<T>> | undefined;
  if (!shared) {
    shared = load();
    kept.set(key, shared);
    shared.catch(() => {
      if (kept.get(key) === shared) kept.delete(key);
    });
  }
  return shared.then((response) => ({ ...response, data: structuredClone(response.data) }));
}

/** Forget every kept list: on sign-out, and between tests. */
export function forgetReferenceLists(): void {
  kept.clear();
}
