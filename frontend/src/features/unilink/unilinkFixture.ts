/** Made-up UniLink answers for tests, in the shapes `apps/ai/unilink/serializers.py` returns. */
import type { Consideration, Gap, Match, MatchPair, Offer, OwnProposal, PaperFound, Submission, SubmissionRow } from "@/types/unilink";

const AT = "2026-12-24T03:00:00Z";
export const IDEA =
  "We want to forecast river floods a day ahead. We will validate the forecast against observed water levels.";

export function makeRow(over: Partial<SubmissionRow> = {}): SubmissionRow {
  return {
    id: "11111111-1111-4111-8111-111111111111", kind: "text", title: "Flood warnings", excerpt: IDEA,
    proposal: null, state: "extracting", reason: "", created_at: AT, updated_at: AT, ...over,
  };
}

export function makeSubmission(over: Partial<Submission> = {}): Submission {
  return {
    id: "11111111-1111-4111-8111-111111111111", kind: "text", title: "Flood warnings", text: IDEA,
    keywords: "", have: "", need: "", proponents: "", adviser: "",
    proposal: null, state: "extracting", reason: "", gaps: null, offers: null, more: null, matches: null, papers: null,
    created_at: AT, updated_at: AT, ...over,
  };
}

export const GAP: Gap = {
  id: 1, type: "data", text: "observed water levels", quote: "We will validate the forecast against observed water levels.",
  plain: "Real measurements of how high the river was.", question: "Where will the observed water levels come from?",
  importance: "critical", found_by: "implied",
};
export const OFFER: Offer = {
  id: 9, type: "data", text: "rainfall records", quote: "We already run twelve rain gauges.",
};

export const THEY_OFFER: MatchPair = {
  direction: "they_offer", item: GAP.id, verdict: "partial", your_quote: GAP.quote,
  their_quote: "We record hourly river gauge readings at six bridges.",
  reason: "Their gauge readings are observed water levels.", concern: "Only six bridges are covered.",
};
export const THEY_NEED: MatchPair = {
  direction: "they_need", item: OFFER.id, verdict: "full", your_quote: OFFER.quote,
  their_quote: "Rainfall will be taken from existing gauges.", reason: "", concern: "",
};

export function makeMatch(over: Partial<Match> = {}): Match {
  return {
    other_field: false, pairs: [THEY_OFFER],
    proposal: {
      id: 40, title: "Scour around bridge piers", abstract: "A study of bridges in flood season.",
      classification_name: "Engineering", authors: ["Ben Sample", "Cora Sample"], pipeline_status: "in_review",
      status_label: "Proposal · In development — not institutionally approved research",
    },
    ...over,
  };
}

export function makePaper(over: Partial<PaperFound> = {}): PaperFound {
  return {
    label: "builds_on", project_quote: "We want to forecast river floods a day ahead.",
    paper_quote: "Longer lead times are left for future work.", reason: "It leaves day-ahead forecasts open.",
    paper: { id: 70, title: "Short-range flood nowcasting", authors: ["Dee Sample"], year: 2024, abstract: "We nowcast floods an hour ahead. Longer lead times are left for future work.", classification_name: "Engineering" }, ...over,
  };
}

export function makeIdea(over: Partial<Consideration> = {}): Consideration {
  return {
    id: 20, kind: "need", type: "", text: "upkeep", quote: "", question: "Who will look after it once the project ends?",
    found_by: "general", seen_in: [], ...over,
  };
}

export const OWN: OwnProposal = {
  id: 12, title: "Floods on small rivers", abstract: IDEA, authors: ["Mia Sample"], adviser: "Ana Sample", classification_name: "Engineering",
};

/** An error as axios rejects it. */
export const refused = (status: number, data: unknown = {}) => ({ response: { status, data, headers: {} } });
