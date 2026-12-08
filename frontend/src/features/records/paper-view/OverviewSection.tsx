import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { recordsApi } from "@/api/records";

import { FOCUS_RING } from "@/components/ui/interaction";
import { PILL_PRIMARY } from "@/components/ui/pillStyles";
import { ActionRequiredPanel } from "@/features/document-requests/ActionRequiredPanel";
import type { Capability } from "@/features/records/capabilities";
import { cn } from "@/lib/utils";
import type { RecordDetail } from "@/types/records";
import { countLabel } from "./threads/threadModel";
import { useReviewThreads } from "./threads/useReviewThreads";
import { WAITING_TARGET } from "../waitingOnYou";
import { CommentsSection } from "./CommentsSection";
import { SectionHeading } from "./headings";
import { IpDocuments } from "./IpDocuments";
import { PaperAiOverview } from "./PaperAiOverview";
import { RelatedPublishedResearch } from "./RelatedPublishedResearch";
import { RelatedWorks } from "./RelatedWorks";

interface OverviewSectionProps {
  record: RecordDetail;
  can: ReadonlySet<Capability>;
  userIsOwner: boolean;
  /** The signed-in viewer, for the comments they write. */
  viewerId: number | null;
  viewerName: string | null;
  /** View, Save, Cite and Share, under the abstract. */
  actions: ReactNode;
  /** Opens Review → Threads filtered to the reviewer who asked. */
  onOpenReviewerThreads: (party: string | null) => void;
  /** Remembers the unfiltered Threads landing before the first step's Link navigates. */
  onPrepareAllThreads: () => void;
  /** Opens Review's Documents tab for document requests and new versions. */
  onOpenDocuments: () => void;
  /** A save returned the Record. */
  onRecordReplaced: (updated: RecordDetail) => void;
}

/**
 * Paper View's Overview (IR-1271, moved out of the page unchanged): what is
 * waiting on the owner first, then the abstract, the AI Overview, IP
 * tagging, related research and the published paper's comments.
 */
export function OverviewSection({
  record,
  userIsOwner,
  viewerId,
  viewerName,
  actions,
  onOpenReviewerThreads,
  onPrepareAllThreads,
  onOpenDocuments,
  onRecordReplaced,
}: OverviewSectionProps) {
  const reviewerThreads = useReviewThreads(record.id, userIsOwner && record.revision.open.length > 0 && record.readiness !== null);

  return (
    <>
      {/* Action required (spec §4.10): what is waiting on the
          owner comes first. The revision banner and the document
          requests below are that, whole; a separate "Your
          submission" summary repeated them and the rail (IR-1264). */}
      {/* Revision requests are answered with a new version in Documents. */}
      {userIsOwner && record.revision.open.length > 0 && (
        <section
          id={WAITING_TARGET.revision}
          tabIndex={-1}
          aria-labelledby="revision-requested-heading"
          className="rounded-card border border-field bg-surface p-4 scroll-mt-20 focus:outline-none"
        >
          <h2
            id="revision-requested-heading"
            className="text-sm font-bold text-accent flex items-center gap-2"
          >
            <i className="fas fa-arrow-rotate-left text-xs" aria-hidden />
            Revision requested
          </h2>
          <p className="text-sm text-accent leading-relaxed mt-1">
            Nothing can be decided on this record until you answer with a new version. Offices
            that already cleared it keep their clearance; only the reviewers who asked look again.
          </p>
          {reviewerThreads.failed && (
            <p role="alert" className="mt-2 text-small text-accent">
              Could not load the reviewers&apos; comments. The reasons and next steps are still available.
            </p>
          )}
          <ul className="mt-3 space-y-3">
            {record.revision.open.map((r) => (
              <li key={r.id} className="text-sm text-ink">
                <p className="font-semibold">
                  {r.label} asked for changes
                  {r.version != null && <span className="font-normal text-ink-quiet"> · on v{r.version}</span>}
                </p>
                {r.reason && (
                  <p className="text-justified mt-1 whitespace-pre-wrap break-words leading-relaxed text-ink-quiet">
                    {r.reason}
                  </p>
                )}
                {(() => {
                  const open = reviewerThreads.sent.filter((thread) => thread.root.party === r.party && thread.root.state === "open");
                  if (open.length === 0) return null;
                  const summary = countLabel(open);
                  const answered = open.filter((thread) => thread.root.answer != null).length;
                  return (
                    <div className="mt-2 space-y-2">
                      <p className="text-small text-ink-quiet">
                        {[summary, `${answered} answered`].filter(Boolean).join(" · ")}
                      </p>
                      <button type="button" onClick={() => onOpenReviewerThreads(r.party)} className={cn(PILL_PRIMARY, FOCUS_RING)}>
                        <i className="fas fa-comments text-2xs" aria-hidden />
                        Read the {r.label}&apos;s comments
                      </button>
                    </div>
                  );
                })()}
              </li>
            ))}
          </ul>
          <div className="mt-4 border-t border-field pt-3">
            <h3 className="text-sm font-semibold text-ink">What to do next</h3>
            <ol className="mt-2 space-y-2 text-sm">
              <li><Link to={`/records/${record.id}?section=review`} onClick={onPrepareAllThreads} className={cn("text-accent hover:underline", FOCUS_RING)}>1. Read and answer the comments <span className="text-ink-quiet">→ Review → Threads</span></Link></li>
              <li><Link to={`/records/${record.id}?section=review&documents=open`} className={cn("text-accent hover:underline", FOCUS_RING)}>2. Upload your changes <span className="text-ink-quiet">→ Documents</span></Link></li>
              <li><Link to={`/records/${record.id}?section=review&documents=open`} className={cn("text-accent hover:underline", FOCUS_RING)}>3. Submit new version <span className="text-ink-quiet">→ Documents</span></Link></li>
            </ol>
          </div>
        </section>
      )}
      {userIsOwner && (
        <ActionRequiredPanel
          id={WAITING_TARGET.document}
          recordId={record.id}
          onOpenDocuments={onOpenDocuments}
        />
      )}

      {record.workflow_state === "rejected" && (
        <div className="rounded-card border border-field bg-surface p-4">
          <p className="text-sm font-bold text-accent flex items-center gap-2">
            <i className="fas fa-circle-xmark text-xs" aria-hidden />
            This record was rejected
          </p>
          <p className="text-sm text-accent leading-relaxed mt-1">
            It cannot be resubmitted. Contact the relevant office if you have questions.
          </p>
        </div>
      )}

      {/* Reading sections are separated by space. */}
      <div className="space-y-8">
      {/* The abstract shares the reading column with its heading and actions. */}
      <section>
        <SectionHeading>Abstract</SectionHeading>
        {record.abstract ? (
          <p className="text-justified text-lg text-ink-quiet leading-7">
            {record.abstract}
          </p>
        ) : (
          <p className="text-sm text-ink-quiet italic">
            No abstract was provided for this record.
          </p>
        )}
        <div className="mt-6 flex flex-wrap items-center gap-x-2 gap-y-2.5">
          {actions}
        </div>
      </section>

      <PaperAiOverview record={record} />

      {/* Where each IP application stands (IR-1356): ITSO sets it; the
          hand-set IP type it replaced is gone. */}
      <IpDocuments
        record={record}
        // A Filed or Approved document changes the paper's IP label, so read it again.
        onChanged={() => {
          recordsApi.detail(record.id).then(({ data }) => onRecordReplaced(data)).catch(() => undefined);
        }}
      />

      {/* The Novelty check (IR-312): the owner's own Proposal only,
          per ADR-029's 2026-09-26 amendment, item 9. */}
      {userIsOwner && record.record_type_name === "Proposal" && (
        <RelatedPublishedResearch recordId={record.id} />
      )}

      <RelatedWorks recordId={record.id} />

      {/* Public comments belong to published papers' Overview only. */}
      {record.pipeline_status === "published" && (
        <CommentsSection recordId={record.id} viewerId={viewerId} viewerName={viewerName} />
      )}
      </div>
    </>
  );
}
