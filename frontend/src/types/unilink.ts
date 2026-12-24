/** UniLink's answers (IR-1454, `apps/ai/unilink/serializers.py`). */

/** `matching` means the gaps are ready and the teams are not. */
export type SubmissionState = "queued" | "extracting" | "matching" | "done" | "failed";

interface SubmissionBase {
  id: string;
  kind: "text" | "proposal";
  /** Empty for a Proposal, which keeps its own title. */
  title: string;
  proposal: { id: number; title: string } | null;
  state: SubmissionState;
  /** A code, set when `state` is `failed`. */
  reason: string;
  created_at: string;
  updated_at: string;
}

export interface SubmissionRow extends SubmissionBase {
  excerpt: string;
}

export interface Submission extends SubmissionBase {
  text: string;
}

export type NewSubmission = { title: string; text: string } | { proposal: number };
