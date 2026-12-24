/**
 * Deletes what older builds kept of the library in this browser. It is never read, uploaded or imported
 * (ADR-044 amendments 2026-11-16; ADR-050 decision 13), or one person's data would reach the next.
 */

const OLD_LIBRARY_KEYS = [
  "iris_reading_history", "iris_record_collections", "iris_starred_records", "iris_saved_opportunities",
] as const;

/** Called on every sign-in, sign-out and session end. */
export function clearOldBrowserLibrary(): void {
  for (const key of OLD_LIBRARY_KEYS) {
    try {
      localStorage.removeItem(key);
    } catch {
      /* storage unavailable: nothing was kept */
    }
  }
}
