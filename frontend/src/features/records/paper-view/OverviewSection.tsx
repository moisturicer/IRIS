import type { ReactNode } from "react";

import { recordsApi } from "@/api/records";
import type { Capability } from "@/features/records/capabilities";
import type { RecordDetail } from "@/types/records";
import { CommentsSection } from "./CommentsSection";
import { SectionHeading } from "./headings";
import { IpDocuments } from "./IpDocuments";
import { PaperAiOverview } from "./PaperAiOverview";
import { RelatedPublishedResearch } from "./RelatedPublishedResearch";
import { RelatedWorks } from "./RelatedWorks";
import { isReaderFacing } from "./readerFacing";
import { isProposal } from "@/features/publish/draft";
import { AlsoPublishedIn } from "./AlsoPublishedIn";
import { PapersToBuildOn, ProposalsBuildingOn } from "./BuildOn";
import { useBuildOn, type BuildOnState } from "./useBuildOn";

/** The papers listed under "Papers to build on", or null until that is known. */
function idsShownAbove(state: BuildOnState): number[] | null {
  if (state.kind === "checking" || state.kind === "loading") return null;
  return state.kind === "ready" ? state.papers.map(({ paper }) => paper.id) : [];
}

interface OverviewSectionProps {
  record: RecordDetail;
  can: ReadonlySet<Capability>;
  userIsOwner: boolean;
  /** The signed-in viewer, for the comments they write. */
  viewerId: number | null;
  viewerName: string | null;
  viewerPhotoUrl?: string | null;
  /** View, Save, Cite and Share, under the abstract. */
  actions: ReactNode;
  /** A save returned the Record. */
  onRecordReplaced: (updated: RecordDetail) => void;
}

/**
 * Paper View's Overview (IR-1271): the abstract, then, on a published paper
 * only, the AI Overview and Related works (IR-1401), IP filing, the owner's
 * novelty check and the published paper's comments. What is waiting on the
 * owner is *Your next steps*, above Record details (`NextSteps`, IR-1401).
 */
export function OverviewSection({
  record,
  userIsOwner,
  viewerId,
  viewerName,
  viewerPhotoUrl = null,
  actions,
  onRecordReplaced,
}: OverviewSectionProps) {
  // What a reader of a published paper uses; a paper in review shows only its review (IR-1401).
  const readerFacing = isReaderFacing(record);
  const buildOn = useBuildOn(record);

  return (
    <>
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

      {/* Where else it was published, under the abstract (IR-1412): what readers
          see, and to reviewers what goes with the submission. */}
      {!isProposal(record.record_type_name ?? "") && <AlsoPublishedIn record={record} variant="overview" />}

      {readerFacing && <PaperAiOverview record={record} />}

      {/* Where each IP application stands (IR-1356): ITSO sets it; the
          hand-set IP type it replaced is gone. */}
      <IpDocuments
        record={record}
        // A Filed or Approved document changes the paper's IP label, so read it again.
        onChanged={() => {
          recordsApi.detail(record.id).then(({ data }) => onRecordReplaced(data)).catch(() => undefined);
        }}
      />

      {!readerFacing && <PapersToBuildOn state={buildOn} userIsOwner={userIsOwner} embargoed={record.embargo?.state === "active"} />}

      {/* The Novelty check (IR-312): the owner's own Proposal only,
          per ADR-029's 2026-09-26 amendment, item 9. */}
      {userIsOwner && record.record_type_name === "Proposal" && (
        <RelatedPublishedResearch
          recordId={record.id}
          shownAbove={idsShownAbove(buildOn)}
        />
      )}

      {readerFacing && <RelatedWorks recordId={record.id} />}

      {readerFacing && <ProposalsBuildingOn state={buildOn} />}

      {/* Public comments belong to published papers' Overview only. */}
      {record.pipeline_status === "published" && (
        <CommentsSection recordId={record.id} viewerId={viewerId} viewerName={viewerName} viewerPhotoUrl={viewerPhotoUrl} />
      )}
      </div>
    </>
  );
}
