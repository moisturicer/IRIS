/** Made-up UniLink answers for tests, in the shapes `apps/ai/unilink/serializers.py` returns. */
import type { Submission, SubmissionRow } from "@/types/unilink";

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
    proposal: null, state: "extracting", reason: "", created_at: AT, updated_at: AT, ...over,
  };
}

/** An error as axios rejects it. */
export const refused = (status: number, data: unknown = {}) => ({ response: { status, data, headers: {} } });
