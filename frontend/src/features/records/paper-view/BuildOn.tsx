import { Button } from "@/components/ui";
import { ProposalCard } from "@/features/discover/ProposalCard";
import { PaperList } from "@/features/unilink/PaperList";

import { SectionHeading } from "./headings";
import type { BuildOnState } from "./useBuildOn";

/** On an open Proposal: up to three published papers it could build on (ADR-082 §11, IR-1459). */
export function PapersToBuildOn({ state, userIsOwner, embargoed }: { state: BuildOnState; userIsOwner: boolean; embargoed: boolean }) {
  if (state.kind === "none" || state.kind === "checking") return null;
  // Only an owner knows whether it is open, so only they are told why nothing is here.
  if (!userIsOwner && (state.kind !== "ready" || state.papers.length === 0)) return null;
  return (
    <section aria-labelledby="papers-to-build-on">
      <SectionHeading id="papers-to-build-on">Papers to build on</SectionHeading>
      {state.kind === "loading" && (
        <div className="h-16 rounded-card bg-surface ring-1 ring-divider animate-pulse motion-reduce:animate-none" aria-hidden />
      )}
      {state.kind === "failed" && (
        <div role="alert" className="flex flex-wrap items-center gap-3">
          <p className="text-body text-ink-quiet">Papers to build on could not be loaded right now.</p>
          <Button type="button" variant="outline" size="sm" onClick={state.retry}>Try again</Button>
        </div>
      )}
      {state.kind === "ready" && state.papers.length === 0 && (
        <p className="text-body text-ink-quiet">
          {embargoed
            ? "IRIS looks for papers to build on after your Adviser or RDCO releases this proposal's embargo."
            : "No published paper to build on has been found yet."}
        </p>
      )}
      {state.kind === "ready" && state.papers.length > 0 && (
        <>
          <p className="mb-4 text-body text-ink-quiet">AI suggested these, and it can be wrong. Each shows a sentence from both.</p>
          <PaperList papers={state.papers} labelledBy="papers-to-build-on" projectLabel={userIsOwner ? undefined : "The proposal says"} />
        </>
      )}
    </section>
  );
}

/** On a published paper: open Proposals that could build on it, as cards only. Silent when there are none. */
export function ProposalsBuildingOn({ state }: { state: BuildOnState }) {
  if (state.kind !== "ready" || state.proposals.length === 0) return null;
  return (
    <section aria-labelledby="proposals-building-on">
      <SectionHeading id="proposals-building-on">Open proposals that could build on this</SectionHeading>
      <p className="mb-3 text-body text-ink-quiet">AI suggested these, and it can be wrong. Their teams chose to be found.</p>
      <ul aria-labelledby="proposals-building-on" className="grid gap-3">
        {state.proposals.map((proposal) => (
          <li key={proposal.id}><ProposalCard proposal={proposal} headingLevel={3} /></li>
        ))}
      </ul>
    </section>
  );
}
