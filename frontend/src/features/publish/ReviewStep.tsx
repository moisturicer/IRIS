/**
 * Publish, step 3: exactly what will be submitted (spec §4.4). It asks no consent:
 * the paper carries its Contact person's AI answer from its draft (ADR-054, IR-791).
 *
 * Every value entered is shown, grouped as Manuscript · Details · Hints, and each
 * group's Edit goes back to the step that owns it. A note says the paper starts
 * embargoed, which the author doesn't choose (ADR-052 as amended for IR-882). Consent is given here,
 * where the submission happens, with the full terms readable in place.
 */
import type { ReactNode } from "react";

import { FOCUS_RING } from "@/components/ui/interaction";
import { PILL_SECONDARY } from "@/components/ui/pillStyles";
import { cn } from "@/lib/utils";

import type { ApiFailure } from "./draft";
import type { ManuscriptMatch } from "@/api/records";
import { Link } from "react-router-dom";
import { DiscoverableField } from "@/features/records/DiscoverableField";
import { usePublishHref } from "./publishLink";

/** The server's names for the fields the Details step edits. */
const DETAIL_FIELDS: Record<string, true> = {
  keywords: true, owner_emails: true, owner_ids: true,
  title: true, abstract: true, adviser: true, authors: true,
  year_accomplished: true, origin: true, publication_year: true, classification: true, psced: true,
};

export interface ReviewSummary {
  keywords?:      string;
  /** The owners' names, joined. */
  owners?:        string;
  typeName:       string;
  fileName:       string | null;
  /** The other documents added to the draft, by name; null when they couldn't be read. */
  documents:      string[] | "loading" | null;
  /** Where else it was published (IR-1412); undefined for a Proposal, null when unread. */
  alsoPublished?: string[] | "loading" | null;
  title:          string;
  abstract:       string;
  adviserName:    string;
  authors:        string[];
  year:           number | undefined;
  origin:         string;
  publicationYear: number | null;
  classification: string | null;
  psced:          string | null;
  hints:          string[];
}

interface ReviewStepProps {
  summary:          ReviewSummary;
  failure:          ApiFailure | null;
  exactMatches?: ManuscriptMatch[];
  likelyMatches?: ManuscriptMatch[];
  matchesAcknowledged?: boolean;
  matchFailure?: string;
  onAcknowledge?: () => void;
  onCheckAgain?: () => void;
  /** Submit again, offered when the server never answered. */
  onRetry:          () => void;
  /** Back to Details, offered when the server faults a Details field. */
  onFixDetails:     () => void;
  /** Labels for the server's field names, so an error reads as the form does. */
  fieldLabels:      Record<string, string>;
  onEditManuscript: () => void;
  onEditDetails:    () => void;
  onEditDocuments:  () => void;
  onEditHints:      () => void;
  /** The owner's Discoverable choice, for a Proposal only (ADR-032 §8, IR-1459). */
  discoverable?:    DiscoverableChoice;
}

export interface DiscoverableChoice {
  checked:  boolean;
  onChange: (checked: boolean) => void;
  /** The server's own words; null when they couldn't be read, and then nothing can be agreed to. */
  consent:  string | "loading" | null;
}

export function ReviewStep({
  summary,
  failure,
  exactMatches = [],
  likelyMatches = [],
  matchesAcknowledged = false,
  matchFailure = "",
  onAcknowledge,
  onCheckAgain,
  onRetry,
  onFixDetails,
  fieldLabels,
  onEditManuscript,
  onEditDetails,
  onEditDocuments,
  onEditHints,
  discoverable,
}: ReviewStepProps) {
  const publishHref = usePublishHref();
  return (
    <div className="flex flex-col gap-section">
      <p className="text-small text-ink-quiet">
        Your paper starts under embargo. Ask IRIS won't use it and it can't be published until your
        Adviser or RDCO releases it. If it may be covered by an agreement or a patent, tell your Adviser.
      </p>

      <Group title="Manuscript" editLabel="Edit manuscript" onEdit={onEditManuscript}>
        <Row term="Type">{summary.typeName}</Row>
        {/* A resumed draft's file name is not kept: the server stores a random one. */}
        <Row term="File">{summary.fileName ?? "Uploaded earlier"}</Row>
      </Group>

      <Group title="Details" editLabel="Edit details" onEdit={onEditDetails}>
        <Row term={summary.typeName === "Proposal" ? "Proposal title" : summary.typeName === "Project" ? "Project title" : "Research title"}>{summary.title}</Row>
        <Row term={summary.typeName === "Proposal" ? "Proposal summary" : summary.typeName === "Project" ? "Project summary" : "Abstract"}>
          <span className="text-justified block whitespace-pre-line">{summary.abstract}</span>
        </Row>
        <Row term="Adviser">{summary.adviserName}</Row>
        <Row term={summary.typeName === "Proposal" || summary.typeName === "Project" ? "Authors or team members" : "Authors"}>{summary.authors.join(", ")}</Row>
        {summary.keywords && <Row term="Keywords">{summary.keywords}</Row>}
        {summary.owners && <Row term="Owners">{summary.owners}</Row>}
        {summary.year != null && <Row term="Year (completed)">{String(summary.year)}</Row>}
        <Row term="Research origin">{summary.origin}</Row>
        {summary.publicationYear != null && <Row term="Publication year">{String(summary.publicationYear)}</Row>}
        {summary.alsoPublished !== undefined && (
          <Row term="Also published in">
            {summary.alsoPublished === "loading"
              ? "Checking…"
              : summary.alsoPublished == null
                ? "Couldn't be listed. They're kept with your draft."
                : summary.alsoPublished.length > 0 ? summary.alsoPublished.join("; ") : "None"}
          </Row>
        )}
      </Group>

      <Group title="Documents" editLabel="Edit documents" onEdit={onEditDocuments}>
        <Row term="Added">
          {summary.documents === "loading"
            ? "Checking…"
            : summary.documents == null
              ? "Couldn't be listed. They're kept with your draft."
              : summary.documents.length > 0 ? summary.documents.join(", ") : "None yet"}
        </Row>
      </Group>

      <Group title="Hints" editLabel="Edit hints" onEdit={onEditHints}>
        <Row term="Field of research">{summary.classification ?? "Not set"}</Row>
        <Row term="PSCED">{summary.psced ?? "Not set"}</Row>
        <Row term="Flagged for your adviser">
          {summary.hints.length > 0 ? summary.hints.join("; ") : "Nothing flagged"}
        </Row>
      </Group>

      {discoverable && (
        <section aria-labelledby="publish-review-visibility" className="rounded-card border border-divider p-card-compact">
          <h3 id="publish-review-visibility" className="text-heading font-semibold text-ink">Who can find it</h3>
          <p className="mb-3 mt-1 text-small text-ink-quiet">Optional. Your review is the same either way, and you can change this while it's in review.</p>
          {discoverable.consent === "loading" ? (
            <p role="status" className="text-small text-ink-quiet">Checking…</p>
          ) : discoverable.consent ? (
            <DiscoverableField checked={discoverable.checked} onChange={discoverable.onChange} consent={discoverable.consent} />
          ) : (
            <p className="text-small text-ink-quiet">This choice couldn't be loaded. You can make it on the proposal's page after you submit.</p>
          )}
        </section>
      )}

      {exactMatches.length > 0 && <section role="alert" className="rounded-card border border-field bg-surface p-4">
        <h3 className="font-semibold">Identical manuscript</h3>
        <p>Choose another file or open the matching record.</p>
        <ul>{exactMatches.map((match) => <li key={match.id}>
          <Link to={match.action === "resume_draft" ? publishHref(match.id) : match.url} className={cn("underline", FOCUS_RING)}>
            {match.action === "resume_draft" ? "Resume draft" : "Open record"}: {match.title}
          </Link>
        </li>)}</ul>
      </section>}
      {likelyMatches.length > 0 && <section aria-labelledby="publish-likely-heading" className="rounded-control border border-divider p-4">
        <h3 id="publish-likely-heading" className="font-semibold">Likely manuscript matches</h3>
        <p>Review these readable records before submitting. A match is a warning, not a plagiarism finding.</p>
        <ul className="mt-2 list-disc pl-5">{likelyMatches.map((match) => <li key={match.id}>
          <Link to={match.action === "resume_draft" ? publishHref(match.id) : match.url} className={cn("underline", FOCUS_RING)}>{match.title}</Link>
          {match.reason === "same_title" ? " — same title" : " — similar title and author"}
        </li>)}</ul>
        <button type="button" onClick={onAcknowledge} disabled={matchesAcknowledged} className={cn(PILL_SECONDARY, FOCUS_RING, "mt-3 min-h-9 px-4")}>
          {matchesAcknowledged ? "Matches acknowledged" : "Acknowledge matches"}
        </button>
      </section>}
      {matchFailure && <div role="alert" className="rounded-card border border-field bg-surface p-4">
        <p>{matchFailure}</p>
        <button type="button" onClick={onCheckAgain} className={cn(PILL_SECONDARY, FOCUS_RING, "mt-2 min-h-9 px-4")}>Check again</button>
      </div>}

      {failure && (
        <div role="alert" className="rounded-card border border-field bg-surface px-4 py-3 text-body text-accent">
          <p className="flex items-start gap-2">
            <i className="fas fa-circle-exclamation mt-0.5 shrink-0" aria-hidden />
            <span>{failure.message}</span>
          </p>
          {Object.keys(failure.fields).length > 0 && (
            <ul className="mt-2 list-disc pl-8">
              {Object.entries(failure.fields).map(([field, message]) => (
                <li key={field}>
                  {fieldLabels[field] ?? field}: {message}
                </li>
              ))}
            </ul>
          )}
          {/* Spec §4.4 jumps back to Details when a field is at fault; the
              ticket keeps step 3. Both hold: the errors are listed here and
              already set on the Details fields, one press away. */}
          {(failure.network || Object.keys(failure.fields).some((f) => f in DETAIL_FIELDS)) && (
            <div className="mt-3 flex flex-wrap gap-2">
              {failure.network && (
                <button type="button" onClick={onRetry} className={cn(PILL_SECONDARY, FOCUS_RING, "min-h-9 px-4")}>
                  Try again
                </button>
              )}
              {Object.keys(failure.fields).some((f) => f in DETAIL_FIELDS) && (
                <button type="button" onClick={onFixDetails} className={cn(PILL_SECONDARY, FOCUS_RING, "min-h-9 px-4")}>
                  Fix in Details
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function Group({
  title,
  editLabel,
  onEdit,
  children,
}: {
  title: string;
  editLabel: string;
  onEdit: () => void;
  children: ReactNode;
}) {
  const id = `publish-review-${title.toLowerCase()}`;
  return (
    <section aria-labelledby={id} className="rounded-card border border-divider p-card-compact">
      <div className="flex items-center justify-between gap-3">
        <h3 id={id} className="text-heading font-semibold text-ink">{title}</h3>
        <button
          type="button"
          onClick={onEdit}
          aria-label={editLabel}
          className={cn("rounded-control px-1 text-body font-semibold text-accent underline-offset-2 hover:underline", FOCUS_RING)}
        >
          Edit
        </button>
      </div>
      <dl className="mt-2 grid gap-x-4 gap-y-2 sm:grid-cols-[10rem_minmax(0,1fr)]">{children}</dl>
    </section>
  );
}

function Row({ term, children }: { term: string; children: ReactNode }) {
  return (
    <>
      <dt className="text-small text-ink-quiet">{term}</dt>
      <dd className="break-words text-body text-ink">{children}</dd>
    </>
  );
}
