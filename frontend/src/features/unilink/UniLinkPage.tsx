/**
 * UniLink (IR-1458, ADR-082): send an idea, or one of your own Proposals, to
 * learn what it is missing and which open Proposals have it.
 */
import { useLocation, useNavigate } from "react-router-dom";

import { PageHeader } from "@/components/layout/PageHeader";
import { submissionPath } from "@/lib/access";
import type { SubmissionRow } from "@/types/unilink";

import { IdeaForm, type Draft } from "./IdeaForm";
import { OwnProposals } from "./OwnProposals";
import { SubmissionList } from "./SubmissionList";

const HEADING = "font-display text-title font-semibold text-ink";

export default function UniLinkPage() {
  const navigate = useNavigate();
  // A stopped submission sends its text back here to be edited.
  const draft = (useLocation().state as { draft?: Draft } | null)?.draft;
  const open = (submission: SubmissionRow) => navigate(submissionPath(submission.id));

  return (
    <>
      <PageHeader title="UniLink" description="Find what your project still needs, and the teams whose open proposals have it." />
      <div className="grid gap-section-lg lg:grid-cols-[minmax(0,1fr)_20rem] xl:grid-cols-[minmax(0,1fr)_24rem]">
        <div className="min-w-0 space-y-section-lg">
          <section aria-labelledby="unilink-idea">
            <h2 id="unilink-idea" className={`mb-4 ${HEADING}`}>Describe your idea</h2>
            <IdeaForm initial={draft} onSent={open} />
          </section>
          <section aria-labelledby="unilink-proposals" className="border-t border-divider pt-section-lg">
            <h2 id="unilink-proposals" className={`mb-4 ${HEADING}`}>Or start from your own proposal</h2>
            <OwnProposals onSent={open} />
          </section>
        </div>
        <section aria-labelledby="unilink-past"
          className="min-w-0 border-t border-divider pt-section-lg lg:border-l lg:border-t-0 lg:pl-section-lg lg:pt-0">
          <h2 id="unilink-past" className={`mb-4 ${HEADING}`}>Your submissions</h2>
          <SubmissionList />
        </section>
      </div>
    </>
  );
}
