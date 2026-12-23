/**
 * Chat-screen message shape, shared by Ask IRIS and Paper Chat (IR-298).
 *
 * A thin view over the backend's Conversation/Turn wire shapes
 * (`types/ai.ts`) rather than a second source of truth: a live answer maps
 * straight onto one of these, and so does a replayed Turn, which is what
 * lets both surfaces render through the same `ChatMessageBubble`.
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
  /**
   * The Passages this reply cited (IR-284). A live answer's citations carry
   * the quote and the record's title; a replayed Turn's carry only the
   * pointer (record, chunk, page) until IR-299 re-resolves the text.
   */
  citations?: ChatCitation[];
  /**
   * The Record cards for those Passages, as the answer returned them.
   *
   * Stored with the reply rather than held in screen state: state reset to
   * `[]` on every conversation switch and did not survive a reload, so the
   * sources panel showed passages whose authors had gone missing — or, worse,
   * cards left over from the previous conversation.
   */
  sources?:   SemanticSearchResult[];
  /** True when retrieval fell back to keyword matching for this reply. */
  degraded?:  boolean;
  /**
   * True when this reply left its Conversation's Record scope because the
   * reader asked to search all papers (IR-298, ADR-026 §9). Undefined for a
   * user message, and for an assistant message in an unscoped Conversation.
   */
  widened?:   boolean;
  /**
   * The standalone question retrieval actually searched with, when this
   * reply answered a rewritten follow-up (IR-296/IR-383). Undefined when
   * resolution did not run or changed nothing -- the reader then saw
   * exactly what they typed searched.
   */
  resolvedQuestion?: string | null;
  /**
   * True when the stream that produced this reply never reached its
   * terminal event — the connection dropped, the vendor timed out, the
   * server restarted (IR-328) — so `content` is whatever text arrived
   * before the cutoff, not the model's complete answer (IR-329).
   */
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
