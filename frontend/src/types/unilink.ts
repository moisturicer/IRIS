/** UniLink's answers (IR-1454, `apps/ai/unilink/serializers.py`). */
import type { ProposalSummary } from "./records";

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

/** Typed beside an idea (IR-1469). The two with names never leave IRIS. */
export interface Details {
  keywords: string;
  have: string;
  need: string;
  proponents: string;
  adviser: string;
}

/** Your own Proposal, as your submission's page shows it. */
export interface OwnProposal {
  id: number;
  title: string;
  abstract: string;
  authors: string[];
  adviser: string;
  classification_name: string;
}

export interface SubmissionRow extends SubmissionBase {
  excerpt: string;
}

/** Something your text needs and doesn't show it has. */
export interface Gap {
  id: number;
  type: string;
  text: string;
  /** The sentence of yours that raised it. */
  quote: string;
  plain: string;
  question: string;
  importance: "critical" | "helpful";
  found_by: string;
}

export interface Offer {
  id: number;
  type: string;
  text: string;
  quote: string;
}

export interface MatchPair {
  direction: "they_offer" | "they_need";
  /** The id of your own gap (`they_offer`) or offer (`they_need`). */
  item: number;
  verdict: "full" | "partial";
  your_quote: string;
  their_quote: string;
  /** Always empty for `they_need`: it would say what the AI thinks they lack. */
  reason: string;
  concern: string;
}

export interface Match {
  other_field: boolean;
  proposal: ProposalSummary;
  pairs: MatchPair[];
}

export interface PaperFound {
  label: "builds_on" | "related";
  project_quote: string;
  paper_quote: string;
  reason: string;
  paper: {
    id: number; title: string; authors: string[]; year: number | null;
    /** Absent where only the paper's card is needed. */
    abstract?: string; classification_name?: string;
  };
}

/** A looser idea: never matched on, and never shown to another team (ADR-082 decision 4). */
export interface Consideration {
  id: number;
  kind: "need" | "offer";
  /** May be empty. */
  type: string;
  text: string;
  quote: string;
  question: string;
  found_by: string;
  seen_in: { id: number; title: string }[];
}

/** Each list is `null` until it is ready, and empty when nothing was found. */
export interface Submission extends Omit<SubmissionBase, "proposal">, Details {
  text: string;
  proposal: OwnProposal | null;
  gaps: Gap[] | null;
  offers: Offer[] | null;
  more: Consideration[] | null;
  matches: Match[] | null;
  papers: PaperFound[] | null;
}

export type NewSubmission = ({ title: string; text: string } & Partial<Details>) | { proposal: number };
