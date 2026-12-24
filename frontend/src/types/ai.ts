/**
 * What an exact metadata count (IR-543) was counted over. Present only on a
 * database count; `total` is of distinct IRIS records, never of unique works.
 */
export interface MetadataCountBasis {
  total: number;
  predicate: string;
  population: string;
  /** When the count was read; a reopened transcript keeps the original. */
  snapshot: string;
  visible: number;
  ai_assessable: number;
  not_ai_assessable: number;
  possible_duplicate_titles: number;
  undated: number | null;
  unit: string;
}

/**
 * A candidate's state in a listing (IR-546). `pending` is only a preview and is
 * never a match; `unassessed` is a paper that was not judged, never a rejection.
 */
export type CandidateState = "pending" | "included" | "excluded" | "uncertain" | "unassessed";

export interface CandidateRow {
  record_id: number;
  /** Absent for a paper IRIS may not read: it is counted, never named. */
  title?: string;
  state: CandidateState;
  restricted?: boolean;
  /** Verbatim text that decided it, and where it came from (final listing only). */
  quote?: string;
  source?: { field: "title" | "abstract" | "passage"; page?: number | null; chunk_id?: number };
}

export interface CandidateCoverage {
  limit: number;
  selected: number;
  included: number;
  excluded: number;
  uncertain: number;
  unassessed: number;
  more_available: boolean;
  search_degraded: boolean;
  changed: boolean;
}

/**
 * Matches among the papers assessed, never a count of the catalogue (IR-547). Derived in code from the
 * candidates.
 */
export interface TopicCount {
  criterion: string;
  method: string;
  version: string;
  basis: "topic_classification_of_selected_candidates";
  matches: number;
  /** Included, excluded and uncertain; `unassessed` papers are not in it. */
  assessed: number;
  excluded: number;
  uncertain: number;
  unassessed: number;
  selected: number;
  limit: number;
  more_available: boolean;
}

/** What one run observed. Not a measure of capacity: a warm run proves nothing about a fresh model. */
export interface ObservedRun {
  cache_hits: number;
  cache_misses: number;
  model_calls: number;
  prompt_tokens_estimated: number;
  stage_ms: { select: number; screen: number; finish: number; total: number };
  note: string;
}

export interface AnswerListing {
  completeness: "matches_found" | "screened" | "exact_count" | "inconclusive";
  wording: string;
  records: { record_id: number; title: string }[];
  /** Every selected candidate in one state each (IR-546). */
  candidates?: CandidateRow[];
  coverage?: CandidateCoverage;
  count?: MetadataCountBasis;
  topic_count?: TopicCount;
  observed?: ObservedRun;
}

export interface ComparisonCitation {
  page: number | null;
  quote: string;
  chunk_id: number;
  marker?: number;
}

export interface ComparisonCell {
  record_id: number;
  state: "reported" | "not_reported" | "unsupported";
  values: { value: string; citations: ComparisonCitation[] }[];
}

/** A comparison built from checked paper facts, separate from answer prose. */
export interface AnswerComparison {
  records: { record_id: number; title: string }[];
  rows: { dimension: string; label: string; cells: ComparisonCell[] }[];
  coverage: {
    record_id?: number;
    title?: string;
    state: "read_fully" | "read_by_section" | "could_not_read" | "not_permitted";
    reason?: string;
  }[];
  removed_claims: number;
}

/** A highlight rectangle as fractions of the page (0-1), left/top origin (IR-334), so any zoom works. */
export interface Region {
  page:   number;
  left:   number;
  top:    number;
  right:  number;
  bottom: number;
}

/**
 * A quoted span with its page (IR-284): what a citation shows a person, where a chunk is how IRIS divides a
 * document (`CONTEXT.md`).
 */
export interface Passage {
  chunk_id:      number;
  record_id:     number;
  record_title:  string;
  /** The page in the source PDF. Null when extraction could not place it. */
  page:          number | null;
  /** The quoted text itself, as the paper words it. */
  text:          string;
  /** The section trail the passage sits under, outermost first. */
  context_path:  string[];
  /** Empty when extraction recovered none: the page opens with nothing drawn, as a wrong box is worse. */
  regions:       Region[];
  score:         number;
}

/** `marker` maps "[2]" in the answer to its quote. No score: it would read as confidence in the claim. */
export type Citation = Omit<Passage, "score"> & { marker: number };

/** A Record card: whose work a Passage came from, for the card the UI renders. */
export interface SemanticSearchResult {
  origin?: import("./records").ResearchOrigin;
  id:             number;
  title:          string;
  abstract:       string;
  authors:        string;          // comma-separated display string
  year:           number | null;
  classification: string | null;
  /** Best passage score, or cosine similarity (signed) for related works. Comparable within one response only. */
  score:          number;
}

/**
 * What the ask endpoint actually ran, so the UI never implies more. With no model the answer is
 * `unavailable` and sources come back unsummarised (ADR-008).
 */
export type AIAnswerMode = "generative" | "no_results" | "unavailable";

/** The index answers are ranked against. Null before anything has been indexed. */
export interface EmbeddingSpaceInfo {
  id:          number;
  model_id:    string;
  dimensions:  number;
  metric:      string;
}

export interface AIStatus {
  comparison_max_records?: number;
  embedding_space:  EmbeddingSpaceInfo | null;
  generative:       boolean;
  /** Records with indexed passages that the asker may read. */
  indexed_records:  number;
}

/**
 * `GET /ai/records/<id>/overview/` (IR-334). `not_indexed` and `unavailable` both carry a null `overview`
 * and render differently.
 */
export interface RecordOverviewResponse {
  state:    "ready" | "generating" | "not_indexed" | "unavailable";
  overview: RecordOverview | null;
  /** Why `unavailable`, when the reader may be told. `no_consent`: the owner said No (IR-792). */
  reason?:  "too_large" | "no_consent";
  /** Present only on `ready` — whether this read hit the cache. */
  cached?:  boolean;
}

export interface RecordOverview {
  text:          string;
  /** The same citation shape chat renders — see `Citation` — but `marker`
   * is the cited page, not a source number: `[12]` cites page 12, carrying
   * every chunk on it (IR-434). */
  citations:     Citation[];
  degraded:      boolean;
  model:         string | null;
  generated_at:  string;
}

export interface AIAnswer {
  comparison?: AnswerComparison;
  turn_id?: number;
  reasoning_summary?: string;
  listing?: AnswerListing;
  /** Answer text, or null when nothing in the corpus matched. */
  answer:    string | null;
  /**
   * The Passages the answer cited, in marker order. Always readable by the
   * asker — retrieval never returns a passage from a Record they may not open.
   */
  citations: Citation[];
  /** The retrieved records themselves, so the UI need not re-fetch each one. */
  sources:   SemanticSearchResult[];
  /** Informational note (e.g. no model reachable, or no matches). */
  message:   string | null;
  mode:      AIAnswerMode;
  /** True when retrieval fell back to keyword matching because the vendor was out. */
  degraded:  boolean;
  /**
   * The Conversation this Turn was appended to, or null for a one-off
   * question that stored nothing (IR-295).
   */
  conversation_id: number | null;
  /**
   * What retrieval actually searched with, when a follow-up was rewritten
   * into a standalone question (IR-296). Null whenever resolution did not
   * run or changed nothing.
   */
  resolved_question: string | null;
  /**
   * True when this answer left its Conversation's Record scope because the
   * caller asked to search all papers instead of just the one being read
   * (IR-298, ADR-026 §9). Always false with no scope to have left.
   */
  widened: boolean;
}

/** A citation of a chunk no longer live (IR-295, IR-299): pointers only, never the quoted text or title. */
export interface ReplayedCitation {
  marker:    number;
  record_id: number;
  chunk_id:  number | null;
  page:      number | null;
}

/** A Passage citation, live or replayed — what the chat UI actually renders. */
export type ChatCitation = Citation | ReplayedCitation;

/** One question-and-answer pair in a persisted Conversation (IR-295). */
export interface ConversationTurn {
  comparison?: AnswerComparison;
  listing?: AnswerListing;
  id:                 number;
  question:           string;
  resolved_question:  string | null;
  answer:             string | null;
  message:            string | null;
  /** `state` on the legacy shape, `mode` under the public protocol (IR-595). */
  state?:             AIAnswerMode;
  mode?:              AIAnswerMode;
  degraded:           boolean;
  widened:            boolean;
  created_at:         string;
  /** Full `Citation` when the cited chunk is still live, `ReplayedCitation` when it was tombstoned (IR-299). */
  citations:          ChatCitation[];
  /**
   * True when a stream never reached `done` (IR-328): a partial answer is still an answer, unlike
   * `unavailable`. Optional only for older fixtures.
   */
  partial?:           boolean;
  /**
   * A short analytical account of the evidence, shown collapsed above the
   * answer (IR-596). Absent on old Turns and whenever no safe summary exists.
   */
  reasoning_summary?: string;
}

/** A Conversation without its Turns — the shape a sidebar lists (IR-295). */
export interface ConversationSummary {
  id:            number;
  title:         string;
  record:        number | null;
  record_title:  string | null;
  turn_count:    number;
  created_at:    string;
  updated_at:    string;
}

/** One Conversation with its full transcript (IR-295). */
/** A Conversation's latest queued run while no Turn shows for it (IR-548): follow it again, or offer Retry. */
export interface LatestAskRun {
  id:            string;
  state:         "queued" | "running" | "failed" | "expired" | "cancelled";
  end_reason:    string;
  question:      string;
  retry_of:      string | null;
  last_sequence: number;
}

export interface ConversationDetail extends ConversationSummary {
  turns: ConversationTurn[];
  latest_run?: LatestAskRun | null;
}

export interface EmbeddingJobStatus {
  id:               number;
  record:           number;
  record_title:     string;
  status:           "queued" | "running" | "done" | "failed";
  error:            string | null;
  celery_task_id:   string | null;
  created_at:       string;
  completed_at:     string | null;
}
