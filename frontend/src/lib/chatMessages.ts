/**
 * `ChatMessage`s from a live answer or a replayed Turn (IR-298), shared by Ask IRIS and Paper Chat
 * (ADR-019) so the two cannot render a Turn differently.
 */
import type { ChatMessage } from "@/types/chat";
import type { ConversationTurn } from "@/types/ai";

export function newChatMessage(
  role: ChatMessage["role"],
  content: string,
  grounding: Pick<ChatMessage, "citations" | "sources" | "degraded" | "widened" | "partial" | "resolvedQuestion" | "reasoningSummary" | "listing" | "comparison" | "question" | "turnId" | "endedRun"> = {},
): ChatMessage {
  return {
    id:        crypto.randomUUID(),
    role,
    content,
    ...grounding,
    createdAt: new Date().toISOString(),
  };
}

/** A stored Turn is one question and one answer; a transcript needs both as messages. */
export function turnToMessages(turn: ConversationTurn): ChatMessage[] {
  return [
    {
      id:        `${turn.id}-q`,
      role:      "user",
      content:   turn.question,
      createdAt: turn.created_at,
    },
    {
      id:        `${turn.id}-a`,
      role:      "assistant",
      content:   turn.answer ?? turn.message ?? "No readable sources matched that question.",
      citations: turn.citations,
      degraded:  turn.degraded,
      widened:   turn.widened,
      partial:   turn.partial,
      reasoningSummary: turn.reasoning_summary || undefined,
      turnId: turn.id,
      listing: turn.listing,
      comparison: turn.comparison,
      question: turn.question,
      resolvedQuestion: turn.resolved_question,
      createdAt: turn.created_at,
    },
  ];
}

/**
 * A retried cut-off answer lands at the end, so only the latest offers it (IR-907). An unanswered run keeps
 * its own Retry wherever it is (IR-548).
 */
export function retryOffered(message: ChatMessage, latestId: string | undefined): boolean {
  return !(message.partial && !message.endedRun) || message.id === latestId;
}
