import type { ReactNode } from "react";

import { ResearchCard } from "@/components/shared/ResearchCard";
import { Button } from "@/components/ui/Button";
import { ProposalStatusLabel } from "@/features/discover/ProposalCard";
import { cn } from "@/lib/utils";
import type { Match, Submission } from "@/types/unilink";

import { KindTag } from "./KindTag";
import { PANEL, SectionHead } from "./SectionHead";
import { StoppedNotice } from "./StoppedNotice";
import { offered, paperKey, pairName, papersOf, strongest, teamKey, teamsOf, wanted } from "./sources";
import { aboutPaper, isFinished, statusLine, STEPS } from "./words";

/** The id of a result's row, so coming back to the page can return to it. */
export const rowId = (owner: string) => `unilink-${owner}`;

const BAND = `mt-6 ${PANEL}`;
/** White under the panel's text, for what isn't a result card. */
const NOTE = "mt-4 rounded-card bg-surface p-4 text-body text-ink-quiet";
/** A maroon focus ring would vanish on the panel. */
const ON_PANEL = "[--iris-focus:var(--iris-action-ink)] [&_a::after]:ring-offset-binding";

/** Discover's cards, for the teams and papers a search found. */
export function Found({ submission, onEdit }: { submission: Submission; onEdit?: () => void }) {
  const teams = teamsOf(submission);
  const papers = papersOf(submission);
  const { state } = submission;
  return (
    <>
      <p role="status" className="sr-only">{statusLine(submission, teams.length)}</p>
      {(submission.matches || state !== "done") && (
        <section aria-labelledby="unilink-teams" className={cn("scroll-mt-20", BAND)}>
          <SectionHead id="unilink-teams" icon="fa-users" tone="panel" title="Teams that may fit" count={teams.length || undefined}>
            {teams.length > 0 && "Picked by AI, which can be wrong. Open one to see the words behind it."}
          </SectionHead>
          {!isFinished(state) && <Progress state={state} />}
          {state === "failed" && <StoppedNotice submission={submission} onEdit={onEdit} />}
          {state === "done" && teams.length === 0 && (
            <div className={NOTE}>
              <p>No open proposal fits yet. New ones open over time, so search again later.</p>
              {onEdit && <Button type="button" variant="outline" size="page" className="mt-3" onClick={onEdit}>Edit your proposal</Button>}
            </div>
          )}
          {teams.length > 0 && (
            <ul aria-labelledby="unilink-teams" className="mt-4 grid gap-3">
              {teams.map((match) => (
                <li key={match.proposal.id} id={rowId(teamKey(match))} className={ON_PANEL}>
                  <ResearchCard compact headingLevel={3} href={`?team=${match.proposal.id}`} title={match.proposal.title}
                    eyebrow={<Area name={match.proposal.classification_name} other={match.other_field} />}
                    reason={<Fits submission={submission} match={match} />}
                    byline={(match.proposal.authors ?? []).join(", ") || undefined}
                    summary={match.proposal.abstract || undefined}
                    status={<ProposalStatusLabel proposal={match.proposal} quiet />} />
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
      {submission.papers && (
        <section aria-labelledby="unilink-papers" className={BAND}>
          <SectionHead id="unilink-papers" icon="fa-book-open" tone="panel" title="Published papers" count={papers.length || undefined}>
            {papers.length > 0 && "Finished research in IRIS, also picked by AI."}
          </SectionHead>
          {papers.length === 0 ? (
            <p className={NOTE}>No paper in IRIS was close enough to show.</p>
          ) : (
            <ul aria-labelledby="unilink-papers" className="mt-4 grid gap-3">
              {papers.map((found) => (
                <li key={found.paper.id} id={rowId(paperKey(found))} className={ON_PANEL}>
                  <ResearchCard compact headingLevel={3} href={`?paper=${found.paper.id}`} title={found.paper.title}
                    eyebrow={<Area name={found.paper.classification_name} />}
                    reason={<p className="break-words text-body text-ink"><strong className="font-semibold">{aboutPaper(found.label)}:</strong> {found.reason}</p>}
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

/** Each step of a running search, and the one it is on. */
function Progress({ state }: { state: Submission["state"] }) {
  const at = STEPS.findIndex(([step]) => step === state);
  return (
    <div className="mt-4 rounded-card border border-divider bg-surface p-4">
      <ol aria-label="Steps" className="space-y-2">
        {STEPS.map(([step, now, otherwise], index) => (
          <li key={step} aria-current={index === at ? "step" : undefined}
            className={cn("flex items-center gap-2.5 text-body", index === at ? "font-semibold text-ink" : "text-ink-quiet")}>
            <i className={cn("w-4 text-center text-small", index < at ? "fas fa-circle-check" : index === at ? "fas fa-circle-notch animate-spin text-accent motion-reduce:animate-none" : "far fa-circle")} aria-hidden />
            {index === at ? now : otherwise}{index < at && <span className="sr-only"> (done)</span>}
          </li>
        ))}
      </ol>
      <p className="mt-3 text-small text-ink-quiet">You can leave this page and come back.</p>
    </div>
  );
}

/** What fits, in your own terms: one need and one offer at most, so a card never becomes a list (ADR-082 §8). */
function Fits({ submission, match }: { submission: Submission; match: Match }) {
  const sides = [["need", strongest(offered(match))], ["offer", strongest(wanted(match))]] as const;
  return (
    <ul aria-label="What fits" className="space-y-1.5">
      {sides.map(([kind, pairs]) => {
        const names = [...new Set(pairs.map((pair) => pairName(submission, pair)))];
        if (names.length === 0) return null;
        return (
          <li key={kind} className="break-words text-body text-ink">
            {/* In one line of text, so a tag can't drift from what it is about. */}
            <span className="mr-2"><KindTag kind={kind} fit={pairs[0].verdict} /></span>
            <span className="font-medium">
              {names[0]}
              {names.length > 1 && <span className="font-normal text-ink-quiet"> and {names.length - 1} more</span>}
            </span>
          </li>
        );
      })}
    </ul>
  );
}

function Area({ name, other = false }: { name?: string | null; other?: boolean }): ReactNode {
  if (!name) return other ? "Another field" : null;
  return <><span className="text-accent">{name}</span>{other && " · another field"}</>;
}
