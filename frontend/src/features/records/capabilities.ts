/**
 * The capabilities adapter (IR-411, ADR-032 §10): screens ask here for the server's action offers instead of
 * comparing role names; `test/roleGuard.test.ts` guards that. The server re-checks every action.
 */
import { PIPELINE_STATUS, type RoleName } from "@/lib/constants";
import type { Capability, RecordDetail, ReviewerSeat } from "@/types/records";

/** ADR-032 §10's action keys; the union lives with the payload that carries it. */
export type { Capability } from "@/types/records";

/**
 * Paper View's sections, in tab order (ADR-032 §10). Participants see Overview · Review, everyone else
 * Overview · Paper, and a published paper opened for review all three (IR-879, IR-1339).
 * An old `?section=files` link is Review's Documents tab.
 */
export const PAPER_SECTIONS = ["overview", "paper", "review"] as const;
export type PaperSection = (typeof PAPER_SECTIONS)[number];


/** Who is looking: the signed-in user, or nobody. */
export type Viewer = { id: number; role_name: RoleName | null };

/** The Record detail fields the adapter reads. */
type CapabilityInputs = Pick<
  RecordDetail,
  | "owners"
  | "can_request_document"
  | "is_participant"
  | "abstract_file"
  | "files"
  | "review_claim"
  | "pipeline_status"
>;

/** Whether the viewer owns the record: the adapter's one client-side input. */
export function isOwner(record: Pick<RecordDetail, "owners">, viewer: Viewer | null): boolean {
  return viewer != null && record.owners.some((o) => o.user === viewer.id);
}

/**
 * Whether the viewer takes part in the review now: they hold a party's active
 * assignment, which is what lets them ask the owner for documents.
 */
export function isReviewing(record: CapabilityInputs, viewer: Viewer | null): boolean {
  return viewer != null && record.can_request_document.length > 0;
}

/**
 * Someone who may read the review: an owner, or anyone who has held an office seat, withdrawn included,
 * as the server's `is_record_participant` (IR-415, IR-1226). An Adviser seat counts only while its holder is
 * the Adviser. Reading is not acting, which comes from `capabilities`.
 */
export function isParticipant(record: CapabilityInputs, viewer: Viewer | null): boolean {
  return viewer != null && (record.is_participant || isOwner(record, viewer) || isReviewing(record, viewer) || record.review_claim != null);
}

/**
 * The viewer's seat that *Open review* records (ADR-032 §4): one not yet
 * opened. Null when every seat is already open, finished, or there is none,
 * so the button then only navigates.
 */
export function seatToOpen(record: Pick<RecordDetail, "my_seats">): ReviewerSeat | null {
  return record.my_seats.find((seat) => seat.state === "assigned") ?? null;
}

/** Whether there is a paper to read: the manuscript, else any attached file. */
export function hasPaper(record: Pick<RecordDetail, "abstract_file" | "files">): boolean {
  return Boolean(record.abstract_file) || record.files.length > 0;
}

/** The server's action offers for this viewer, as a set (IR-418: a pass-through). */
export function capabilitiesFor(record: Pick<RecordDetail, "capabilities">): ReadonlySet<Capability> {
  return new Set(record.capabilities);
}

/** A `?section=` value Paper View knows, else null. */
export function asSection(value: string | null): PaperSection | null {
  return (PAPER_SECTIONS as readonly string[]).includes(value ?? "") ? (value as PaperSection) : null;
}

/** The parameter that keeps a published paper open for its review (IR-1339). */
export const REVIEW_PARAM = "review";

/**
 * Whether the address opens the paper for its review (IR-1339). `?section=review`, `?section=files` and
 * `?documents=open` count too, so older links work; `?review=open` keeps it across tabs.
 */
export function asksForReview(search: URLSearchParams): boolean {
  const section = search.get("section");
  return search.get(REVIEW_PARAM) === "open" || section === "review" || section === "files" || search.get("documents") === "open";
}

/** Where My Library and My Reviews open a published paper: its review (IR-1339). */
export const reviewHref = (recordId: number, section: PaperSection = "review") =>
  `/records/${recordId}?section=${section}&${REVIEW_PARAM}=open`;

/**
 * A participant sees the review before publication, and after only when the address opens it (IR-1339),
 * so an author finding their paper in Discover sees what its readers see.
 */
export function showsReview(record: CapabilityInputs, viewer: Viewer | null, reviewAsked: boolean): boolean {
  return isParticipant(record, viewer) && (reviewAsked || record.pipeline_status !== PIPELINE_STATUS.PUBLISHED);
}

/**
 * The sections this viewer may open, in tab order. A participant reads the paper inside Review, so has no
 * Paper section, except on a published paper with its review open (IR-879, IR-1339).
 */
export function sectionsFor(record: CapabilityInputs, viewer: Viewer | null, reviewAsked = false): PaperSection[] {
  const review = showsReview(record, viewer, reviewAsked);
  const published = record.pipeline_status === PIPELINE_STATUS.PUBLISHED;
  return PAPER_SECTIONS.filter((section) => {
    switch (section) {
      case "overview":
        return true;
      case "paper":
        return (!review || published) && hasPaper(record);
      case "review":
        return review;
    }
  });
}

/**
 * Where a `?section=` value lands for this viewer (IR-879): a participant's
 * old Paper or Files link opens Review, and Files also opens the Documents
 * drawer. Null for a value Paper View doesn't know.
 */
export function landingSection(
  value: string | null,
  sections: readonly PaperSection[],
): { section: PaperSection; documents: boolean } | null {
  if (value === "files") return { section: sections.includes("review") ? "review" : "overview", documents: sections.includes("review") };
  const section = asSection(value);
  if (section == null) return null;
  if (section === "paper" && !sections.includes("paper") && sections.includes("review")) {
    return { section: "review", documents: false };
  }
  return { section: sections.includes(section) ? section : "overview", documents: false };
}
