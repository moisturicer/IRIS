/** What the sidebar says about a proposal, a team or a paper. Each line is short, and opens for the rest (IR-1469). */
import { Fragment, useId, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";

import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import type { Match, MatchPair, PaperFound, Submission } from "@/types/unilink";

import { Cite, Quoted } from "./Cite";
import { MoreToConsider } from "./MoreToConsider";
import { MINE, needsOf, offered, paperKey, teamKey, teamsOf, wanted } from "./sources";
import { aboutPaper, capital, withoutArticle, type Draft } from "./words";

/** One list of what you need and offer, and how many teams each found. */
export function PlanSummary({ submission, onAdd }: { submission: Submission; onAdd?: (change: (draft: Draft) => Draft) => void }) {
  const needs = needsOf(submission);
  const offers = submission.offers ?? [];
  const more = submission.more ?? [];
  const teams = submission.matches ? teamsOf(submission) : null;
  const forNeed = (id: number) => (teams ?? []).filter((match) => offered(match).some((pair) => pair.item === id));
  const forOffer = (id: number) => (teams ?? []).filter((match) => wanted(match).some((pair) => pair.item === id));
  const count = (matches: Match[]) => (matches.length === 0 ? <span key="n" className="font-semibold text-attention">None</span> : `${matches.length}`);

  return (
    <>
      <Part title="Matched on" aside={teams && "Teams"}>
        {needs.length + offers.length === 0 ? (
          <p className="py-2 text-body text-ink-quiet">Nothing clear yet. Say what you need, then search again.</p>
        ) : (
          <Lines label="Matched on">
            {needs.map((gap) => {
              const matches = forNeed(gap.id);
              return (
                <Line key={`n${gap.id}`} kind="need" key_={gap.importance === "critical"} text={capital(gap.text)}
                  cites={<Cite owner={MINE} quote={gap.quote} />} tags={[teams && count(matches)]}>
                  {gap.plain && <p className="text-ink-quiet">{gap.plain}</p>}
                  <Quoted owner={MINE} quote={gap.quote} />
                  <TeamLinks matches={matches} />
                </Line>
              );
            })}
            {offers.map((offer) => {
              const matches = forOffer(offer.id);
              return (
                <Line key={`o${offer.id}`} kind="offer" text={capital(withoutArticle(offer.text))}
                  cites={<Cite owner={MINE} quote={offer.quote} />} tags={[teams && (matches.length ? `${matches.length}` : "–")]}>
                  <Quoted owner={MINE} quote={offer.quote} />
                  <TeamLinks matches={matches} />
                </Line>
              );
            })}
          </Lines>
        )}
      </Part>
      {more.length > 0 && <MoreToConsider items={more} onAdd={onAdd} />}
    </>
  );
}

/** Where one team meets your proposal. What they want is in their own words only (ADR-082 §8). */
export function TeamSummary({ submission, match }: { submission: Submission; match: Match }) {
  const owner = teamKey(match);
  const name = (pair: MatchPair) => {
    const list = pair.direction === "they_offer" ? submission.gaps : submission.offers;
    const text = list?.find((item) => item.id === pair.item)?.text;
    return text ? capital(withoutArticle(text)) : pair.direction === "they_offer" ? "Something you need" : "Something you offer";
  };
  const line = (pair: MatchPair) => (
    <Line key={`${pair.direction}-${pair.item}-${pair.their_quote}`} kind={pair.direction === "they_offer" ? "need" : "offer"} text={name(pair)}
      cites={<><Cite owner={owner} quote={pair.their_quote} /><Cite owner={MINE} quote={pair.your_quote} /></>}
      tags={[pair.direction === "they_offer" && pair.verdict === "partial" && "Partial", pair.concern && <span key="v" className="font-semibold text-attention">Verify</span>]}>
      {pair.reason && <p className="text-ink-quiet">{pair.reason}</p>}
      {pair.concern && (
        <p className="flex items-start gap-2 rounded-control bg-review-wash px-3 py-2 text-ink">
          <i className="fas fa-triangle-exclamation mt-1 text-2xs text-review" aria-hidden /><span><strong className="font-semibold">Verify:</strong> {pair.concern}</span>
        </p>
      )}
      <Quoted owner={owner} quote={pair.their_quote} label={match.proposal.title} />
      <Quoted owner={MINE} quote={pair.your_quote} />
    </Line>
  );
  return (
    <Part title="Matched on">
      <Lines label="Matched on">{[...offered(match), ...wanted(match)].map(line)}</Lines>
    </Part>
  );
}

export function PaperSummary({ found }: { found: PaperFound }) {
  return (
    <Part title={aboutPaper(found.label)}>
      <p className="mt-1 break-words text-body text-ink">{found.reason}</p>
      <div className="mt-3 space-y-2">
        <Quoted owner={paperKey(found)} quote={found.paper_quote} label={found.paper.title} />
        <Quoted owner={MINE} quote={found.project_quote} />
      </div>
    </Part>
  );
}

function Part({ title, aside, children }: { title: string; aside?: ReactNode; children: ReactNode }) {
  return (
    <section className="mt-5 first:mt-0">
      <h3 className="flex items-center gap-2 text-small font-semibold text-ink">
        <i className="fas fa-link text-2xs text-accent" aria-hidden />{title}
        {aside && <span className="ml-auto text-2xs font-medium text-ink-quiet">{aside}</span>}
      </h3>
      {children}
    </section>
  );
}

function Lines({ label, children }: { label: string; children: ReactNode }) {
  return <ul aria-label={label} className="mt-1 divide-y divide-divider/70">{children}</ul>;
}

const KIND = { need: "Need", offer: "Offer" } as const;

/** One row: what kind, what, its numbers, and a count. The whole row opens it; the numbers stay their own buttons. */
function Line({ kind, key_ = false, text, cites, tags, children }: {
  kind: keyof typeof KIND; key_?: boolean; text: string; cites: ReactNode; tags: ReactNode[]; children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const shown = tags.filter(Boolean);
  return (
    <li>
      <div className={cn("group relative flex min-h-11 items-start gap-2.5 py-2.5")}>
        <button type="button" aria-expanded={open} aria-controls={`${id}-more`} aria-labelledby={`${id}-kind ${id}-text`} onClick={() => setOpen(!open)}
          className={cn("mt-px w-11 shrink-0 text-left after:absolute after:inset-0 after:rounded-control after:content-['']",
            "focus-visible:outline-none focus-visible:after:ring-2 focus-visible:after:ring-focus")}>
          <span id={`${id}-kind`} className={cn("inline-block rounded-control px-1.5 py-px text-2xs font-semibold",
            kind === "need" ? "bg-accent/10 text-accent" : "bg-disabled-surface text-ink-quiet")}>{KIND[kind]}</span>
        </button>
        <p className="min-w-0 flex-1 break-words text-body text-ink">
          <span id={`${id}-text`} className={cn("group-hover:text-accent", key_ && "font-semibold", COLOUR_TRANSITION)}>{text}</span>
          {key_ && <span className="sr-only"> (key)</span>}
          <span className="whitespace-nowrap">{cites}</span>
        </p>
        {shown.length > 0 && (
          <p className="max-w-[40%] shrink-0 pt-px text-right text-small tabular-nums text-ink-quiet">
            {shown.map((tag, at) => <Fragment key={at}>{at > 0 && " · "}{tag}</Fragment>)}
          </p>
        )}
        <i className={cn("fas fa-chevron-down mt-1.5 text-2xs text-ink-quiet transition-transform duration-150 motion-reduce:transition-none", open && "rotate-180")} aria-hidden />
      </div>
      <div id={`${id}-more`} hidden={!open} className="mb-3 space-y-2.5 break-words rounded-control bg-selected p-3 text-small text-ink">{children}</div>
    </li>
  );
}

function TeamLinks({ matches }: { matches: Match[] }) {
  if (matches.length === 0) return null;
  return (
    <ul aria-label="Teams" className="divide-y divide-divider overflow-hidden rounded-control border border-divider bg-surface">
      {matches.map(({ proposal }) => (
        <li key={proposal.id}>
          <Link to={teamAddress(proposal.id)}
            className={cn("group/team flex min-h-11 items-center gap-2.5 px-3 py-2 font-medium text-ink hover:bg-selected", COLOUR_TRANSITION, FOCUS_RING)}>
            <span aria-hidden className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-accent/10 text-accent">
              <i className="fas fa-users text-label" />
            </span>
            <span className="min-w-0 flex-1 break-words">{proposal.title}</span>
            <i className="fas fa-arrow-right text-2xs text-ink-quiet transition-transform duration-150 group-hover/team:translate-x-0.5 group-hover/team:text-accent motion-reduce:transition-none" aria-hidden />
          </Link>
        </li>
      ))}
    </ul>
  );
}

export const teamAddress = (id: number) => `?team=${id}`;
