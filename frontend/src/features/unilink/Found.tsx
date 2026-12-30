import type { ReactNode } from "react";

import { ResearchCard } from "@/components/shared/ResearchCard";
import { Button } from "@/components/ui/Button";
import { ProposalStatusLabel } from "@/features/discover/ProposalCard";
import type { Match, Submission } from "@/types/unilink";

import { StoppedNotice } from "./StoppedNotice";
import { offered, paperKey, papersOf, teamKey, teamsOf, wanted } from "./sources";
import { aboutPaper, isFinished, progressLabel, withoutArticle } from "./words";

/** The id of a result's row, so coming back to the page can return to it. */
export const rowId = (owner: string) => `unilink-${owner}`;

const HEADING = "font-display text-title font-semibold text-ink";

/** Why a team is here, in your terms. Never what the AI thinks they lack (ADR-082 §8). */
export function whyHere(submission: Submission, match: Match): string[] {
  const has = new Set(offered(match).map((pair) => pair.item)).size;
  const all = submission.gaps?.length ?? 0;
  const wants = wanted(match);
  const why: string[] = [];
  if (has > 0) {
    why.push(all <= 1 ? "May have what you need" : has >= all ? `May have all ${all} things you need` : `May have ${has} of the ${all} things you need`);
  }
  if (wants.length > 0) {
    const item = submission.offers?.find((offer) => offer.id === wants[0].item)?.text;
    why.push(item && has === 0 ? `May want your ${withoutArticle(item)}` : "May want what you have");
  }
  return why;
}

/** Discover's cards, for the teams and papers a search found. */
export function Found({ submission, onEdit }: { submission: Submission; onEdit?: () => void }) {
  const teams = teamsOf(submission);
  const papers = papersOf(submission);
  const { state } = submission;
  return (
    <>
      {(submission.matches || state !== "done") && (
        <section aria-labelledby="unilink-teams" className="scroll-mt-20 mt-section-lg border-t border-divider pt-section-lg">
          <h2 id="unilink-teams" className={HEADING}>Teams that may fit</h2>
          {!isFinished(state) && (
            <p className="mt-2 flex items-start gap-2.5 text-body text-ink">
              <i className="fas fa-circle-notch mt-1 animate-spin text-accent motion-reduce:animate-none" aria-hidden />
              <span>{progressLabel(state)}. You can leave this page and come back.</span>
            </p>
          )}
          {state === "failed" && <StoppedNotice submission={submission} onEdit={onEdit} />}
          {state === "done" && teams.length === 0 && (
            <>
              <p className="mt-2 text-body text-ink-quiet">No open proposal fits yet. New ones open over time, so search again later.</p>
              {onEdit && <Button type="button" variant="outline" size="page" className="mt-3" onClick={onEdit}>Edit your proposal</Button>}
            </>
          )}
          {teams.length > 0 && (
            <ul aria-labelledby="unilink-teams" className="mt-4 grid gap-3">
              {teams.map((match) => (
                <li key={match.proposal.id} id={rowId(teamKey(match))}>
                  <ResearchCard compact headingLevel={3} href={`?team=${match.proposal.id}`} title={match.proposal.title}
                    eyebrow={<Eyebrow area={match.proposal.classification_name} other={match.other_field} why={whyHere(submission, match)} />}
                    byline={(match.proposal.authors ?? []).join(", ") || undefined}
                    summary={match.proposal.abstract || undefined}
                    status={<ProposalStatusLabel proposal={match.proposal} />} />
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
      {submission.papers && (
        <section aria-labelledby="unilink-papers" className="mt-section-lg border-t border-divider pt-section-lg">
          <h2 id="unilink-papers" className={HEADING}>Published papers</h2>
          {papers.length === 0 ? (
            <p className="mt-2 text-body text-ink-quiet">No paper in IRIS was close enough to show.</p>
          ) : (
            <ul aria-labelledby="unilink-papers" className="mt-4 grid gap-3">
              {papers.map((found) => (
                <li key={found.paper.id} id={rowId(paperKey(found))}>
                  <ResearchCard compact headingLevel={3} href={`?paper=${found.paper.id}`} title={found.paper.title}
                    eyebrow={<Eyebrow area={found.paper.classification_name} why={[aboutPaper(found.label)]} />}
                    meta={found.paper.year ? `Published ${found.paper.year}` : undefined}
                    byline={(found.paper.authors ?? []).join(", ") || undefined}
                    summary={found.paper.abstract || undefined} />
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </>
  );
}

function Eyebrow({ area, other = false, why }: { area?: string | null; other?: boolean; why: string[] }): ReactNode {
  return (
    <span className="flex flex-wrap items-center gap-x-1.5 gap-y-1">
      {area && <span className="text-accent">{area}{other && <span className="text-ink-quiet"> · another field</span>}</span>}
      {!area && other && <span className="text-ink-quiet">Another field</span>}
      {why.map((one) => <span key={one} className="inline-flex rounded-control bg-disabled-surface px-1.5 py-0.5 text-label font-medium text-ink-quiet">{one}</span>)}
    </span>
  );
}
