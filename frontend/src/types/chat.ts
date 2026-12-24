/**
 * Chat message shape shared by Ask IRIS and Paper Chat (IR-298): live answers and replayed Turns both map
 * onto it.
 */
import type { ExactCount } from "@/features/ai/counts/breakdown";
import type { StatedValues } from "@/features/ai/values/statedValues";
import type { ChatCitation, SemanticSearchResult, AnswerListing, AnswerComparison } from "./ai";

export type ChatRole = "user" | "assistant";

/** How a queued run ended without its answer (IR-548). */
export type EndedRunState = "cancelled" | "failed" | "expired";

/** A paper an answer names by title, and the record it links to. */
export interface NamedPaper { title: string; record_id: number }

export interface ChatMessage {
  turnId?: number;
  /** Papers named in «guillemets» that link to their overview. */
  papers?: NamedPaper[];
  /** Exact breakdowns the runtime computed for this answer (IR-1441). */
  counts?: ExactCount[];
  /** When those were counted. */
  countedAt?: string;
  /** Tables of this answer whose values the runtime found in the cited passages (IR-1450). */
  stated?: StatedValues[];
  listing?: AnswerListing;
  comparison?: AnswerComparison;
  question?: string;
  id:         string;
  role:       ChatRole;
  content:    string;
  /** The Passages this reply cited (IR-284); a replayed Turn carries only pointers (IR-299). */
  citations?: ChatCitation[];
  /** Stored with the reply: screen state was lost on reload and could show another conversation's cards. */
  sources?:   SemanticSearchResult[];
  /** True when retrieval fell back to keyword matching for this reply. */
  degraded?:  boolean;
  /**
   * True when this reply left its Conversation's Record scope because the
   * reader asked to search all papers (IR-298, ADR-026 §9). Undefined for a
   * user message, and for an assistant message in an unscoped Conversation.
   */
  widened?:   boolean;
  /** The rewritten question retrieval searched with (IR-296, IR-383); undefined when nothing changed. */
  resolvedQuestion?: string | null;
  /** The stream never reached its terminal event, so `content` may be cut short (IR-328, IR-329). */
  partial?:   boolean;
  /**
   * The approved reasoning summary (IR-596), shown collapsed above the answer.
   * Never folded into `content`; undefined when the server sent none.
   */
  reasoningSummary?: string;
  /**
   * The queued run this reply stands for when it ended without an answer
   * (IR-548): stopped by the reader, failed or out of time. What a Retry
   * acts on. Undefined for every reply that carries an answer.
   */
  endedRun?:  { id: string; state: EndedRunState };
  createdAt:  string;
}
