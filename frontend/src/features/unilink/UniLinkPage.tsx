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
import { SectionHead } from "./SectionHead";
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
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem] xl:grid-cols-[minmax(0,1fr)_24rem]">
        <section aria-labelledby="unilink-add" className="min-w-0 self-start rounded-card border border-divider bg-surface p-4 sm:p-6">
          <SectionHead id="unilink-add" icon="fa-plus" tone="accent" title="Add a proposal">Upload its sheet or type it, then find teams.</SectionHead>
          <div className="mt-5"><ProposalForm initial={draft} onSent={(submission) => navigate(submissionPath(submission.id))} /></div>
        </section>
        <section aria-labelledby="unilink-past" className="min-w-0 self-start rounded-card bg-accent/10 p-4 sm:p-5">
          <div className="mb-4"><SectionHead id="unilink-past" icon="fa-folder-open" title="Your proposals" /></div>
          <ProposalList />
        </section>
      </div>
    </>
  );
}
