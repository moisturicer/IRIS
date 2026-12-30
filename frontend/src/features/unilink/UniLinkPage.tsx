/**
 * UniLink (ADR-082, IR-1469): add a proposal, by uploading its sheet, typing it
 * typing it or choosing one in IRIS, and find the teams whose open proposals fit it.
 */
import { useLocation, useNavigate } from "react-router-dom";

import { ButtonLink } from "@/components/ui/Button";

import { PageHeader } from "@/components/layout/PageHeader";
import { submissionPath } from "@/lib/access";

import { ProposalForm } from "./ProposalForm";
import { ProposalList } from "./ProposalList";
import type { Draft } from "./words";

export default function UniLinkPage() {
  const navigate = useNavigate();
  // Edit on a proposal's page sends everything typed back here.
  const draft = (useLocation().state as { draft?: Draft } | null)?.draft;

  return (
    <>
      <PageHeader title="Find a team"
        description="Add your proposal. UniLink looks for teams that have what you need, or want what you have."
        actions={(
          <ButtonLink to="/?tab=proposals" variant="outline" size="md">
            <i className="fas fa-compass text-small" aria-hidden />Browse open proposals
          </ButtonLink>
        )} />
      <div className="grid gap-section-lg lg:grid-cols-[minmax(0,1fr)_20rem] xl:grid-cols-[minmax(0,1fr)_24rem]">
        <ProposalForm initial={draft} onSent={(submission) => navigate(submissionPath(submission.id))} />
        <section aria-labelledby="unilink-past"
          className="min-w-0 border-t border-divider pt-section-lg lg:border-l lg:border-t-0 lg:pl-8 lg:pt-0">
          <h2 id="unilink-past" className="mb-4 font-display text-title font-semibold text-ink">Your proposals</h2>
          <ProposalList />
        </section>
      </div>
    </>
  );
}
