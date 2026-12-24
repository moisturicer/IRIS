/**
 * A decider's unsent comment or reason, kept in `sessionStorage` so closing the dialog to read the paper loses
 * nothing (IR-270, IR-143). Keyed by user, record and outcome, so another user on this tab never sees it and
 * nothing is cleared on sign-out (IR-931).
 */
import type { DecisionOutcome } from "@/types/records";

const KEY_PREFIX = "iris_decision_draft:";
const OUTCOMES: readonly DecisionOutcome[] = ["accept", "publish", "keep_unlisted", "reject"];

/** Who is signed in; none means nothing is read, written or cleared. */
type UserId = number | null | undefined;

function keyFor(userId: number, recordId: number, outcome: DecisionOutcome): string {
  return `${KEY_PREFIX}${userId}:${recordId}:${outcome}`;
}

export function readDecisionDraft(userId: UserId, recordId: number, outcome: DecisionOutcome): string {
  if (userId == null) return "";
  try {
    return sessionStorage.getItem(keyFor(userId, recordId, outcome)) ?? "";
  } catch {
    return "";
  }
}

/** Keep this text, or forget it once it is blank again. */
export function writeDecisionDraft(userId: UserId, recordId: number, outcome: DecisionOutcome, text: string): void {
  if (userId == null) return;
  try {
    if (text.trim() === "") sessionStorage.removeItem(keyFor(userId, recordId, outcome));
    else sessionStorage.setItem(keyFor(userId, recordId, outcome), text);
  } catch {
    // Storage refused or full: the decider keeps typing either way.
  }
}

/** Forget every draft for this record -- once it is actually decided. */
export function clearDecisionDrafts(userId: UserId, recordId: number): void {
  if (userId == null) return;
  for (const outcome of OUTCOMES) {
    try {
      sessionStorage.removeItem(keyFor(userId, recordId, outcome));
    } catch {
      // As above.
    }
  }
}
