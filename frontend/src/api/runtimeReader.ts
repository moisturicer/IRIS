import { apiClient } from "./client";

export const READER_PROTOCOL = "runs-reader-1";

export type Depth = "ordinary" | "deep";
/**
 * The passage a question was asked about, as the server shows it (IR-581): whole while the
 * paper is readable, `current` false once it was replaced; only `available: false` otherwise.
 */
export type ReaderSelection =
  | { available: true; record_id: number; page: number; quote: string; manuscript_revision: string; current: boolean }
  | { available: false };
/** What a question about a selection sends; the server verifies every field (IR-581). */
export interface SelectionRequest { record_id: number; manuscript_revision: string | null; page: number; quote: string }
export interface ReaderRun {
  protocol: typeof READER_PROTOCOL;
  id: string;
  conversation_id: string;
  /** What the run is for: a question, or the reader's request to condense the conversation (IR-754). Absent from older servers. */
  kind?: "ask" | "compact";
  state: "queued" | "running" | "completed" | "cancelled" | "conflict" | "expired" | "failed" | "deleted";
  question: string;
  base_revision: number;
  version: number;
  created_at?: string;
  finished_at?: string | null;
  depth: Depth;
  awaiting_reader: boolean;
  sources_available: boolean;
  /** The run this one retries, and the run that retried this one (IR-726). Absent from older servers. */
  retry_of?: string | null;
  retried_by?: string | null;
  /** Where this view ends in the run's journal: a reconnect asks for what came after it (IR-726). */
  cursor?: number;
  plan: null | { revision: number; steps: { id: string; title: string; status: "pending" | "in_progress" | "done" | "blocked" }[] };
  context: null | { estimated: true; used_tokens: number; capacity_tokens: number };
  /** What the run is doing now: a coarse phase and its latest step. Null once it ends. */
  activity?: null | ReaderActivity;
  /** The answer as the model is writing it, before it is checked; absent once the Turn commits. */
  draft?: string;
  /** Tokens the provider reported for this run's model calls. */
  usage?: null | ReaderUsage;
  /** Older context condensed into a summary; the original Turns stay (IR-735). Absent from older servers. */
  compaction?: null | { compactions: number; turns_compacted: number; last: "compacted" | "kept" };
  capabilities: { manual_compaction: boolean };
  /** The passage this question was asked about, if any (IR-581). Absent from older servers. */
  selection?: ReaderSelection | null;
  /** Ids of the reader's images sent with this question, in order (IR-1444). Absent from older servers. */
  attachments?: string[];
}
export interface ReaderActivity {
  phase: "waiting" | "working";
  label: string;
  /** When this phase began (ISO). */
  since: string;
  step: null | { kind: "read" | "search" | "catalogue" | "recall"; label: string; detail: string[] };
}
export interface ReaderUsage {
  calls: number;
  /** Prompt plus completion tokens the provider reported for this run. */
  total_tokens: number;
  /** The latest call's prompt: how full the model's context window is. */
  context_tokens: number;
  capacity_tokens: number | null;
  /** Held back for the answer. */
  reserved_tokens: number | null;
  /** The prompt size at which older context is compacted; null when compaction is off. */
  compacts_at_tokens: number | null;
}
export interface ReaderConversationSummary { id: string; title: string; record_id: number | null; updated_at: string }
export interface ReaderConversation {
  protocol: typeof READER_PROTOCOL;
  id: string;
  revision: number;
  /** The reader's own name for it, or its first question (IR-1160). Absent from older servers. */
  title?: string;
  runs: ReaderRun[];
  turns: { id: string; run_id: string; ordinal: number; question: string; answer: string; kind: string;
    citations: { record_id: number; page: number; quote: string; revision: string;
      /** The paper's title while the reader can read it (IR-1167). */
      title?: string | null;
      regions?: { page: number; left: number; top: number; right: number; bottom: number }[] }[];
    papers?: { title: string; record_id: number }[];
    created_at?: string;
    /** What the runtime counted or read for this answer; `readCounts` and `readStated` pick out what the page draws (IR-1441, IR-1450). */
    facts?: unknown }[];
}

/** The longest title a reader may give a Conversation (IR-1160). */
export const TITLE_MAX = 200;
export const TITLE_TOO_LONG = `A title can be at most ${TITLE_MAX} characters.`;

/** A Conversation saved as a file (IR-1167). */
export interface ConversationFile { blob: Blob; filename: string }

export const activeRun = (run: ReaderRun) => run.state === "queued" || run.state === "running";
/** Ended without an answer, so the reader may ask the same question again. */
export const retryable = (run: ReaderRun) =>
  (run.state === "cancelled" || run.state === "expired" || run.state === "failed")
  && run.kind !== "compact" && !run.retried_by;
export const compactionRun = (run: ReaderRun) => run.kind === "compact";

export const RELOAD_TO_RECONNECT = "Please reload to reconnect to Ask IRIS.";

/** The server speaks a reader protocol this page does not. */
export class ProtocolMismatch extends Error {}

function checked<T extends { protocol: string }>(data: T): T {
  if (data.protocol !== READER_PROTOCOL) throw new ProtocolMismatch(RELOAD_TO_RECONNECT);
  return data;
}

/** Same-origin edge injects server credentials; none are held by the browser. */
export function runtimeReader(scope?: number | (() => number | undefined)) {
  // A function is read on every request, so one reader can widen from a paper to all papers.
  const config = () => {
    const recordId = typeof scope === "function" ? scope() : scope;
    return { baseURL: "/api/v1", headers: { "X-IRIS-Protocol": READER_PROTOCOL,
      ...(recordId ? { "X-IRIS-Record": String(recordId) } : {}) } };
  };
  const base = "/ai/runtime";
  return {
    async submit(question: string, depth: Depth, key: string, conversation?: ReaderConversation,
      selection?: SelectionRequest, attachments?: readonly string[]) {
      const { data } = await apiClient.post<ReaderRun>(`${base}/runs`, {
        question, depth, ...(conversation ? { conversation_id: conversation.id, base_revision: conversation.revision } : {}),
        ...(selection ? { selection } : {}),
        ...(attachments?.length ? { attachments } : {}),
      }, { ...config(), headers: { ...config().headers, "Idempotency-Key": key } });
      return checked(data);
    },
    async status(id: string) {
      const { data } = await apiClient.get<ReaderRun>(`${base}/runs/${encodeURIComponent(id)}`, config());
      return checked(data);
    },
    async stop(id: string) {
      const { data } = await apiClient.post<ReaderRun>(`${base}/runs/${encodeURIComponent(id)}/cancel`, {}, config());
      return checked(data);
    },
    /** Ask again after a run ended without an answer: a new run linked to the first; the key makes a repeated click one request. */
    async retry(id: string, key: string) {
      const { data } = await apiClient.post<ReaderRun>(`${base}/runs/${encodeURIComponent(id)}/retry`, {},
        { ...config(), headers: { ...config().headers, "Idempotency-Key": key } });
      return checked(data);
    },
    /** One page of the reader's Conversations, newest first; `q` searches their questions and answers. */
    async list(params: { q?: string; before?: string } = {}) {
      const { data } = await apiClient.get<{ protocol: string; conversations: ReaderConversationSummary[]; next: string | null }>(
        `${base}/conversations`, {
          ...config(), params: { ...(params.q ? { q: params.q } : {}), ...(params.before ? { before: params.before } : {}) },
        });
      checked(data);
      return { conversations: data.conversations, next: data.next ?? null };
    },
    /** Renames a Conversation; blank restores its first question. Resolves to the title now shown (IR-1160). */
    async rename(id: string, title: string) {
      const { data } = await apiClient.patch<{ protocol: string; title: string }>(
        `${base}/conversations/${encodeURIComponent(id)}`, { title }, config());
      return checked(data).title;
    },
    /** The Conversation as the reader sees it, as a Markdown file (IR-1167). */
    async download(id: string): Promise<ConversationFile> {
      const response = await apiClient.get<Blob>(`${base}/conversations/${encodeURIComponent(id)}/export`,
        { ...config(), responseType: "blob" });
      const match = /filename="([^"]+)"/.exec(String(response.headers?.["content-disposition"] ?? ""));
      return { blob: response.data, filename: match?.[1] ?? "conversation.md" };
    },
    async remove(id: string) {
      await apiClient.delete(`${base}/conversations/${encodeURIComponent(id)}`, config());
    },
    async reopen(id: string) {
      const { data } = await apiClient.get<ReaderConversation>(`${base}/conversations/${encodeURIComponent(id)}`, config());
      return checked(data);
    },
  };
}
