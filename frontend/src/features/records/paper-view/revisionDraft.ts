/**
 * A reviewer's unsent revision request, kept in `sessionStorage` like a decision draft (IR-272, IR-143),
 * keyed by user and record (IR-931).
 */
const KEY_PREFIX = "iris_revision_draft:";

/** Who is signed in; none means nothing is read, written or cleared. */
type UserId = number | null | undefined;

function keyFor(userId: number, recordId: number): string {
  return `${KEY_PREFIX}${userId}:${recordId}`;
}

export function readRevisionDraft(userId: UserId, recordId: number): string {
  if (userId == null) return "";
  try {
    return sessionStorage.getItem(keyFor(userId, recordId)) ?? "";
  } catch {
    return "";
  }
}

/** Keep this reason, or forget it once it is blank again. */
export function writeRevisionDraft(userId: UserId, recordId: number, reason: string): void {
  if (userId == null) return;
  try {
    if (reason.trim() === "") sessionStorage.removeItem(keyFor(userId, recordId));
    else sessionStorage.setItem(keyFor(userId, recordId), reason);
  } catch {
    // Storage refused or full: the reviewer keeps typing either way.
  }
}

/** Forget it -- once the request is actually made. */
export function clearRevisionDraft(userId: UserId, recordId: number): void {
  writeRevisionDraft(userId, recordId, "");
}
