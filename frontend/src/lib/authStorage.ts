/**
 * No token is persisted in browser storage (ADR-072): refresh is an `HttpOnly` cookie, access lives in
 * memory. This clears keys earlier versions wrote, until no pilot browser can still hold one.
 */
const LEGACY_KEYS = ["iris_refresh_token", "refresh_token", "access_token"] as const;

export function clearAuthSession(): void {
  for (const key of LEGACY_KEYS) {
    localStorage.removeItem(key);
    sessionStorage.removeItem(key);
  }
}
