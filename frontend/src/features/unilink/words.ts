import type { Submission, SubmissionRow, SubmissionState } from "@/types/unilink";

/** `core/text_limits.py`: the server refuses anything longer. */
export const MAX_TEXT = 10_000;
export const MAX_TITLE = 500;

export function isFinished(state: SubmissionState): boolean {
  return state === "done" || state === "failed";
}

const STATE_LABEL: Record<SubmissionState, string> = {
  queued: "Waiting to start",
  extracting: "Reading",
  matching: "Finding teams",
  done: "Finished",
  failed: "Stopped",
};

export function stateLabel(state: SubmissionState): string {
  return STATE_LABEL[state] ?? "In progress";
}

/** What to call a submission: its own title, or the start of what was typed. */
export function submissionName(item: SubmissionRow | Submission): string {
  if (item.proposal) return item.proposal.title;
  if (item.title.trim()) return item.title;
  return "excerpt" in item && item.excerpt ? item.excerpt : "Your idea";
}

/** Why a Proposal isn't open yet (`ProposalReason`, ADR-081 §2), and what to do about each. */
const NOT_OPEN: Record<string, string> = {
  not_in_review: "It isn't in review. Submit it for review first.",
  not_discoverable: "It isn't Discoverable. Make it Discoverable so other teams can find it.",
  not_released: "It hasn't been released yet. Ask your Adviser or RDCO to release it.",
  unreleased_ip: "It's marked for IP protection. ITSO has to release it first.",
  no_consent: "Its Contact person hasn't said AI may use their papers. They can answer in Settings.",
};

export function notOpenSteps(reasons: string[]): string[] {
  return reasons.flatMap((reason) => (NOT_OPEN[reason] ? [NOT_OPEN[reason]] : []));
}

interface Stopped {
  title: string;
  next: string;
  /** Sending the same thing again could work. */
  again: boolean;
}

const BUSY: Stopped = {
  title: "The AI service didn't answer",
  next: "Nothing is wrong with what you sent. Search again in a few minutes.",
  again: true,
};

/** Why a run stopped, by the server's code. An unknown code reads as a fault of ours. */
export function whyStopped(reason: string, kind: Submission["kind"]): Stopped {
  switch (reason) {
    case "busy":
    case "timed_out":
    case "model_unavailable":
      return BUSY;
    case "spending_refused":
      return { title: "UniLink has reached its spending limit", next: "Nothing is wrong with what you sent. Search again later.", again: true };
    case "too_long":
      return {
        title: "This is too long to read",
        next: kind === "proposal" ? "Shorten the proposal's abstract, or paste a shorter version as text." : "Shorten it, then send it again.",
        again: false,
      };
    case "out_of_date":
      return { title: "The proposal changed after this search", next: "Search again to use its new title and abstract.", again: true };
    case "no_longer_allowed":
      return {
        title: "UniLink can't read this proposal any more",
        next: "Check that it's still in review, Discoverable and released, then search again.",
        again: true,
      };
    default:
      return { title: "Something went wrong in IRIS", next: "Search again. If it stops a second time, try rewording what you sent.", again: true };
  }
}

const TYPE_LABEL: Record<string, string> = {
  data: "Data", equipment: "Equipment", method: "Method", expertise: "Expertise",
  access: "Access", software: "Software", channel: "Way to reach people",
};

/** `null` for a type this page doesn't know, or none. */
export function typeLabel(type: string): string | null {
  return TYPE_LABEL[type] ?? null;
}
