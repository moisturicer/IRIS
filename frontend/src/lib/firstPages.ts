/**
 * Discover's first-page images, kept in memory for the session (IR-1241; never `localStorage`, ADR-044 §7).
 * The server sends them `no-store` (IR-821).
 *
 * - 404 means no image and is remembered; 202 means one is being drawn, so ask again next time.
 * - Emptied and every object URL revoked when `sessionEpoch` moves (shared PC).
 * - A read answered in a later session than it started in is dropped.
 */
import { useAuthStore } from "@/store/auth.store";

/** An object URL for the image, or `null`: the record has none. */
type Known = string | null;

const known = new Map<number, Known>();

/** The session a read starts in, to pass back when it is answered. */
export function firstPageSession(): number {
  return useAuthStore.getState().sessionEpoch;
}

/** What this session knows: a URL, `null` for none, `undefined` if never asked. */
export function knownFirstPage(recordId: number): Known | undefined {
  return known.get(recordId);
}

/** Keep ``image`` for the session and return its URL, unless the session moved. */
export function rememberFirstPage(recordId: number, image: Blob, session: number): string | undefined {
  if (session !== firstPageSession()) return undefined;
  const already = known.get(recordId);
  if (already) return already;
  const url = URL.createObjectURL(image);
  known.set(recordId, url);
  return url;
}

export function rememberNoFirstPage(recordId: number, session: number): void {
  if (session !== firstPageSession()) return;
  if (!known.has(recordId)) known.set(recordId, null);
}

/** Forget everything and revoke every URL. Called on every session change. */
export function forgetFirstPages(): void {
  for (const url of known.values()) if (url) URL.revokeObjectURL(url);
  known.clear();
}

useAuthStore.subscribe((state, previous) => {
  if (state.sessionEpoch !== previous.sessionEpoch) forgetFirstPages();
});
