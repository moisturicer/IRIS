/**
 * The owner's next steps (IR-1401): one card at the top of Paper View's right
 * column, above Record details, while a reviewer has asked for something. It
 * replaced the Overview's *Revision requested* box and *Action required*
 * panel, which stood above the abstract as two large boxes.
 *
 * Who asked, when and why, then numbered steps, each done, current or to come:
 *
 * - **A revision** (and any documents with it): *Answer the comments*,
 *   *Upload what was asked*, *Submit new version*.
 * - **Documents alone**: *Upload what was asked*, *Submit added documents*.
 *
 * Step 1 opens each asker's comments and counts the answered ones. The
 * upload step lists every requested document with its status, its Template
 * and any reason an upload was refused, in the reviewer's words as text.
 * One *Continue in Documents* opens the Documents tab, the one place an owner
 * uploads and submits (IR-1318). The Library's *Waiting on you* links land
 * here (`WAITING_TARGET`). Nothing renders while nothing is asked.
 */
import { useCallback, useEffect, useId, useState, type ReactNode } from "react";

import { recordsApi } from "@/api/records";
import { FOCUS_RING } from "@/components/ui/interaction";
import { PILL_PRIMARY } from "@/components/ui/pillStyles";
import { ItemStatusChip } from "@/features/document-requests/itemStatus";
import { RequestedTemplate } from "@/features/document-requests/RequestedTemplate";
import { GuideUnavailable, useRequirementGuide } from "@/features/guidelines/requirementGuide";
import { errorDetail } from "@/lib/errorDetail";
import { cn, formatDate, joinLabels } from "@/lib/utils";
import type { DocumentRequest, DocumentRequestItem, RecordDetail } from "@/types/records";

import { WAITING_TARGET } from "../waitingOnYou";
import { countLabel } from "./threads/threadModel";
import { useReviewThreads } from "./threads/useReviewThreads";

type StepState = "done" | "current" | "todo";

interface Step {
  title: string;
  /** Whether this step is finished, before the current one is worked out. */
  finished: boolean;
  id?: string;
  body?: ReactNode;
}

interface Props {
  record: RecordDetail;
  /** Opens the review's Threads on one asker's comments. */
  onOpenReviewerThreads: (party: string) => void;
  /** Opens the review's Documents tab. */
  onOpenDocuments: () => void;
}

export function NextSteps({ record, onOpenReviewerThreads, onOpenDocuments }: Props) {
  const headingId = useId();
  const revisions = record.revision.open;
  const revising = revisions.length > 0;
  const [requests, setRequests] = useState<DocumentRequest[] | null>(null);
  const [failed, setFailed] = useState<string | null>(null);
  const threads = useReviewThreads(record.id, revising && record.readiness !== null);
  const guideRead = useRequirementGuide();

  const load = useCallback(
    () => recordsApi.documentRequests(record.id)
      .then(({ data }) => { setRequests(data); setFailed(null); })
      .catch((error: unknown) => {
        setFailed(errorDetail(error, "Could not load the documents reviewers asked for. Reload the page to try again."));
      }),
    [record.id],
  );
  useEffect(() => { void load(); }, [load]);

  // A withdrawn request is never shown: the reviewer no longer needs it (IR-263).
  const open = (requests ?? []).filter((r) => r.state === "open");
  if (!revising && open.length === 0 && !failed) return null;

  const items = open.flatMap((r) => r.items.map((item) => ({ item, asker: r.label })));
  const supplied = items.filter(({ item }) => item.state !== "missing" && item.state !== "rejected").length;
  const hint = record.revision.new_version;
  const unsent = hint?.unsent;
  const anythingUnsent = !!unsent && (unsent.manuscript || unsent.details || unsent.uploads.length > 0);

  const asked: (string | null | undefined)[] = revising ? revisions.map((r) => r.party) : [];
  const openThreads = threads.sent.filter((t) => asked.includes(t.root.party) && t.root.state === "open");
  const answered = openThreads.filter((t) => t.root.answer != null).length;

  const uploadBody = (
    <>
      {items.length > 0 ? (
        <>
          <p className="text-label text-ink-quiet">{supplied} of {items.length} uploaded</p>
          <GuideUnavailable read={guideRead} what="The requested documents' Templates" />
          <ul aria-label="Requested documents" className="mt-2 space-y-2">
            {items.map(({ item, asker }) => (
              <RequestedItem key={item.id} item={item} asker={asker}
                requirement={guideRead.guide?.requirement(item.slot) ?? null} />
            ))}
          </ul>
        </>
      ) : (
        <p className="text-label text-ink-quiet">Revise the manuscript or documents in Documents.</p>
      )}
      {failed && <p role="alert" className="mt-1 text-label text-accent">{failed}</p>}
    </>
  );

  const steps: Step[] = revising
    ? [
        {
          title: "Answer the comments",
          finished: threads.loaded && answered === openThreads.length,
          body: (
            <>
              {threads.failed ? (
                <p role="alert" className="text-label text-accent">Could not load the reviewers&apos; comments.</p>
              ) : threads.loaded && (openThreads.length === 0 || new Set(openThreads.map((t) => t.root.party)).size > 1) && (
                <p className="text-label text-ink-quiet">
                  {openThreads.length === 0 ? "No comments to answer" : `${answered} of ${openThreads.length} answered`}
                </p>
              )}
              {/* Each asker with open comments: what kind, how many answered,
                  and a way to them (IR-1382). One with none has no link. */}
              <ul className="mt-1 space-y-1">
                {revisions.map((r) => {
                  const theirs = openThreads.filter((t) => t.root.party === r.party);
                  if (theirs.length === 0) return null;
                  const theirsAnswered = theirs.filter((t) => t.root.answer != null).length;
                  return (
                    <li key={r.id}>
                      <button type="button" onClick={() => onOpenReviewerThreads(r.party)}
                        className={cn("rounded-control text-label font-semibold text-accent hover:underline", FOCUS_RING)}>
                        Read the {r.label}&apos;s comments
                      </button>
                      <p className="text-label text-ink-quiet">
                        {[countLabel(theirs), `${theirsAnswered} answered`].filter(Boolean).join(" · ")}
                      </p>
                    </li>
                  );
                })}
              </ul>
            </>
          ),
        },
        {
          title: "Upload what was asked",
          id: WAITING_TARGET.document,
          finished: items.length > 0 ? supplied === items.length : anythingUnsent,
          body: uploadBody,
        },
        {
          title: "Submit new version",
          finished: false,
          body: hint && (
            <p className="text-label text-ink-quiet">
              {hint.blocked ?? [
                hint.rereview.length > 0 && `${joinLabels(hint.rereview)} ${hint.rereview.length === 1 ? "reviews" : "review"} v${hint.number}.`,
                hint.kept.length > 0 && `${joinLabels(hint.kept)} ${hint.kept.length === 1 ? "keeps its" : "keep their"} clearance.`,
              ].filter(Boolean).join(" ")}
            </p>
          ),
        },
      ]
    : [
        { title: "Upload what was asked", id: WAITING_TARGET.document, finished: items.length > 0 && supplied === items.length, body: uploadBody },
        {
          title: "Submit added documents",
          finished: false,
          body: <p className="text-label text-ink-quiet">Nothing is sent until you submit in Documents.</p>,
        },
      ];
  // The first step not finished is the current one; later ones are to come.
  const current = steps.findIndex((s) => !s.finished);
  const states: StepState[] = steps.map((_, i) => (current === -1 || i < current ? "done" : i === current ? "current" : "todo"));

  return (
    <section
      id={WAITING_TARGET.revision}
      tabIndex={-1}
      aria-labelledby={headingId}
      className="scroll-mt-20 rounded-card border border-action-line/40 bg-surface p-card-compact shadow-card focus:outline-none"
    >
      <div className="flex flex-wrap items-center gap-2 border-b border-divider/70 pb-3">
        <h2 id={headingId} className="font-display text-title font-semibold text-accent">Your next steps</h2>
        <span className="rounded-full border border-action-line px-2 text-label font-semibold text-accent">
          {revising ? "Revision" : "Documents"}
        </span>
      </div>

      <div className="mt-3 space-y-3">
        {revisions.map((r) => (
          <Asked key={`r${r.id}`} who={`${r.label} asked for changes`} by={r.requested_by} at={r.created_at}
            version={r.version} reason={r.reason} />
        ))}
        {open.map((r) => (
          <Asked key={`d${r.id}`} who={`${r.label} asked for documents`} by={r.requested_by} at={r.created_at}
            reason={r.message} />
        ))}
      </div>

      <ol aria-label="Steps" className="mt-4">
        {steps.map((step, i) => (
          <li key={step.title} id={step.id} tabIndex={step.id ? -1 : undefined}
            className="relative flex gap-3 pb-4 last:pb-0 focus:outline-none">
            {i < steps.length - 1 && (
              <span className={cn("absolute bottom-1 left-3 top-7 w-px", states[i] === "done" ? "bg-accent" : "bg-divider")} aria-hidden />
            )}
            <StepDot n={i + 1} state={states[i]} />
            <div className="min-w-0 pt-0.5">
              <p className={cn("text-small font-semibold", states[i] === "todo" ? "text-ink-quiet" : "text-ink")}>
                {step.title}
                <span className="sr-only">, {states[i] === "done" ? "done" : states[i] === "current" ? "current step" : "to come"}</span>
              </p>
              {step.body}
            </div>
          </li>
        ))}
      </ol>

      <button type="button" onClick={onOpenDocuments} className={cn(PILL_PRIMARY, FOCUS_RING, "mt-4 w-full justify-center")}>
        Continue in Documents
      </button>
    </section>
  );
}

function Asked({ who, by, at, version, reason }: {
  who: string; by: string | null; at: string; version?: number | null; reason: string | null;
}) {
  return (
    <div>
      <p className="text-small font-semibold text-ink">{who}</p>
      <p className="text-label text-ink-quiet">
        {[by, formatDate(at, "MMM d"), version != null ? `on v${version}` : null].filter(Boolean).join(" · ")}
      </p>
      {/* A text node, never innerHTML: the reviewer's words, exactly (ADR-022 §Security). */}
      {reason && (
        <p className="mt-1.5 whitespace-pre-line break-words border-l-2 border-action-line/50 pl-3 text-small text-ink">
          {reason}
        </p>
      )}
    </div>
  );
}

function RequestedItem({ item, asker, requirement }: {
  item: DocumentRequestItem;
  asker: string;
  requirement: Parameters<typeof RequestedTemplate>[0]["requirement"];
}) {
  return (
    <li className="text-label">
      <div className="flex items-start justify-between gap-2">
        <span className="min-w-0 break-words pt-0.5 font-semibold text-ink">{item.label}</span>
        <span className="shrink-0"><ItemStatusChip item={item} /></span>
      </div>
      {(item.template_name || requirement?.template_name) && (
        <div className="mt-0.5"><RequestedTemplate item={item} requirement={requirement} asker={asker} /></div>
      )}
      {item.state === "missing" && item.rejection_reason && (
        <p className="mt-0.5 break-words text-accent">
          {asker} did not accept your last upload: “{item.rejection_reason}”
        </p>
      )}
    </li>
  );
}

function StepDot({ n, state }: { n: number; state: StepState }) {
  return (
    <span aria-hidden className={cn(
      "relative z-[1] flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-label font-bold",
      state === "done" && "bg-action text-action-ink",
      state === "current" && "border-2 border-accent bg-surface text-accent",
      state === "todo" && "border border-divider bg-surface text-ink-quiet",
    )}>
      {state === "done" ? (
        <svg viewBox="0 0 16 16" className="h-3 w-3">
          <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      ) : n}
    </span>
  );
}
