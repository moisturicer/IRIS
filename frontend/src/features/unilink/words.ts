import type { Details, NewSubmission, Submission, SubmissionRow, SubmissionState } from "@/types/unilink";

/** `core/text_limits.py`: the server refuses anything longer. */
export const MAX_TEXT = 10_000;
export const MAX_TITLE = 500;

/** What the form holds, and what Edit gives back to it. */
export interface Draft extends Details { title: string; text: string }
export const EMPTY_DRAFT: Draft = { title: "", text: "", keywords: "", have: "", need: "", proponents: "", adviser: "" };

/** Everything typed for a submission, to edit or to send again. */
export function draftOf({ title, text, keywords, have, need, proponents, adviser }: Submission): Draft {
  return {
    title, text, keywords: keywords ?? "", have: have ?? "", need: need ?? "",
    proponents: proponents ?? "", adviser: adviser ?? "",
  };
}

/** A draft as it is sent: spaces trimmed, and empty details left out. */
export function asSent({ title, text, ...details }: Draft): NewSubmission {
  const filled = Object.entries(details).map(([name, value]) => [name, value.trim()]).filter(([, value]) => value);
  return { title: title.trim(), text, ...Object.fromEntries(filled) };
}

/** Everything the AI reads shares one limit (`serializers.py`). */
export function readLength({ text, keywords, have, need }: Draft): number {
  return text.length + keywords.length + have.length + need.length;
}

export function isFinished(state: SubmissionState): boolean {
  return state === "done" || state === "failed";
}

/** Always names the search, so it isn't read as the proposal's own review. */
const STATE_LABEL: Record<SubmissionState, string> = {
  queued: "Search waiting",
  extracting: "Searching",
  matching: "Searching",
  done: "Search finished",
  failed: "Search stopped",
};

export function stateLabel(state: SubmissionState): string {
  return STATE_LABEL[state] ?? "Searching";
}

const PROGRESS: Partial<Record<SubmissionState, string>> = {
  queued: "Waiting to start", extracting: "Reading your proposal", matching: "Finding teams",
};

/** Each step while it runs, and before or after. */
export const STEPS = [
  ["queued", "Waiting to start", "Start"], ["extracting", "Reading your proposal", "Read your proposal"], ["matching", "Finding teams", "Find teams"],
] as const;

/** Where a running search is, as a sentence's start. */
export function progressLabel(state: SubmissionState): string {
  return PROGRESS[state] ?? "Searching";
}

/** Your proposal's state, in a few words for a screen reader. */
export function statusLine(submission: Submission, teams: number): string {
  if (!isFinished(submission.state)) return progressLabel(submission.state);
  if (submission.state === "failed") return "Search stopped";
  if (submission.matches === null) return "";
  return teams === 0 ? "No team fits yet" : teams === 1 ? "1 team may fit" : `${teams} teams may fit`;
}

/** Never "continues": that is a real link (ADR-082 §11). */
export const aboutPaper = (label: string) => (label === "builds_on" ? "Could build on" : "Related");

export const withoutArticle = (text: string) => text.replace(/^(?:an?|the|our)\s+/i, "");
export const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
/** "a, b and c" */
export const listed = (items: string[]) => (items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items.at(-1)}`);

/** A draft with looser ideas added to what you have and need. */
export function withIdeas(draft: Draft, needs: string[], offers: string[]): Draft {
  const add = (text: string, verb: string, items: string[]) =>
    [text.trim(), items.length > 0 && `We also ${verb} ${listed(items)}.`].filter(Boolean).join(" ");
  return { ...draft, need: add(draft.need, "need", needs), have: add(draft.have, "have", offers) };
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
        next: kind === "proposal" ? "Shorten the proposal's abstract, or type a shorter version." : "Shorten it, then send it again.",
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
      return { title: "Something went wrong in IRIS", next: "Search again. If it stops a second time, try rewording it.", again: true };
  }
}
