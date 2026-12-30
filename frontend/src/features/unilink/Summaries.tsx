/** What the sidebar says about a proposal, a team or a paper. Each line is short, and opens for the rest (IR-1469). */
import { Fragment, useId, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";

import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { TONES } from "@/components/ui/statusTones";
import { cn } from "@/lib/utils";
import type { Match, MatchPair, PaperFound, Submission } from "@/types/unilink";

import { Cite, Quoted } from "./Cite";
import { MoreToConsider } from "./MoreToConsider";
import { MINE, needsOf, offered, paperKey, teamKey, teamsOf, wanted } from "./sources";
import { aboutPaper, capital, withoutArticle, type Draft } from "./words";

/** Your needs and offers, and which teams each one led to. */
export function PlanSummary({ submission, onAdd }: { submission: Submission; onAdd?: (change: (draft: Draft) => Draft) => void }) {
  const needs = needsOf(submission);
  const offers = submission.offers ?? [];
  const more = submission.more ?? [];
  const teams = submission.matches ? teamsOf(submission) : null;
  const forNeed = (id: number) => (teams ?? []).filter((match) => offered(match).some((pair) => pair.item === id));
  const forOffer = (id: number) => (teams ?? []).filter((match) => wanted(match).some((pair) => pair.item === id));
  const counted = (matches: Match[]) => (matches.length === 1 ? "1 team" : `${matches.length} teams`);

  return (
    <>
      <Part title="You need">
        {needs.length === 0 && <p className="py-2 text-body text-ink-quiet">No clear need found. Say what you need, then search again.</p>}
        {needs.length > 0 && (
          <Lines label="You need">
            {needs.map((gap) => {
              const matches = forNeed(gap.id);
              return (
                <Line key={gap.id} text={capital(gap.text)} cites={<Cite owner={MINE} quote={gap.quote} />}
                  tags={[gap.importance === "critical" && <strong key="key" className="font-semibold text-ink">Key</strong>,
                    teams && (matches.length ? counted(matches) : <span key="none" className={cn("rounded-full px-1.5", TONES.attention)}>No team</span>)]}>
                  {gap.plain && <p>{gap.plain}</p>}
                  <Quoted owner={MINE} quote={gap.quote} />
                  <TeamLinks matches={matches} />
                </Line>
              );
            })}
          </Lines>
        )}
      </Part>
      {offers.length > 0 && (
        <Part title="You can offer">
          <Lines label="You can offer">
            {offers.map((offer) => {
              const matches = forOffer(offer.id);
              return (
                <Line key={offer.id} text={capital(withoutArticle(offer.text))} cites={<Cite owner={MINE} quote={offer.quote} />}
                  tags={[matches.length > 0 && counted(matches)]}>
                  <Quoted owner={MINE} quote={offer.quote} />
                  <TeamLinks matches={matches} />
                </Line>
              );
            })}
          </Lines>
        </Part>
      )}
      {more.length > 0 && <MoreToConsider items={more} onAdd={onAdd} />}
    </>
  );
}

/** How one team may fit. What they may want is in their own words only (ADR-082 §8). */
export function TeamSummary({ submission, match }: { submission: Submission; match: Match }) {
  const owner = teamKey(match);
  const have = offered(match);
  const want = wanted(match);
  const name = (pair: MatchPair) => {
    const list = pair.direction === "they_offer" ? submission.gaps : submission.offers;
    const text = list?.find((item) => item.id === pair.item)?.text;
    return text ? capital(withoutArticle(text)) : pair.direction === "they_offer" ? "Something you need" : "Something you have";
  };
  const line = (pair: MatchPair) => (
    <Line key={`${pair.item}-${pair.their_quote}`} text={name(pair)}
      cites={<><Cite owner={owner} quote={pair.their_quote} /><Cite owner={MINE} quote={pair.your_quote} /></>}
      tags={[pair.direction === "they_offer" && pair.verdict === "partial" && "Partly", pair.concern && <strong key="check" className="font-semibold text-attention">Check first</strong>]}>
      {pair.reason && <p>{pair.reason}</p>}
      {pair.concern && <p><strong className="font-semibold">Check first:</strong> {pair.concern}</p>}
      <Quoted owner={owner} quote={pair.their_quote} />
      <Quoted owner={MINE} quote={pair.your_quote} />
    </Line>
  );
  return (
    <>
      {have.length > 0 && <Part title="They may have"><Lines label="They may have">{have.map(line)}</Lines></Part>}
      {want.length > 0 && <Part title="They may want"><Lines label="They may want">{want.map(line)}</Lines></Part>}
    </>
  );
}

export function PaperSummary({ found }: { found: PaperFound }) {
  return (
    <Part title={aboutPaper(found.label)}>
      <p className="mt-1 break-words text-body text-ink">{found.reason}</p>
      <div className="mt-3 space-y-2">
        <Quoted owner={paperKey(found)} quote={found.paper_quote} />
        <Quoted owner={MINE} quote={found.project_quote} />
      </div>
    </Part>
  );
}

function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-5 first:mt-0">
      <h3 className="text-small font-semibold text-ink-quiet">{title}</h3>
      {children}
    </section>
  );
}

function Lines({ label, children }: { label: string; children: ReactNode }) {
  return <ul aria-label={label} className="divide-y divide-divider/70">{children}</ul>;
}

/** One short line with its numbers. The whole line opens it; the numbers stay their own buttons. */
function Line({ text, cites, tags, children }: { text: string; cites: ReactNode; tags: ReactNode[]; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const shown = tags.filter(Boolean);
  return (
    <li>
      <div className="group relative flex min-h-11 items-start gap-2 py-2.5">
        <button type="button" aria-expanded={open} aria-controls={`${id}-more`} aria-labelledby={`${id}-text`} onClick={() => setOpen(!open)}
          className={cn("mt-0.5 w-4 shrink-0 text-ink-quiet after:absolute after:inset-0 after:rounded-control after:content-['']",
            "focus-visible:outline-none focus-visible:after:ring-2 focus-visible:after:ring-focus")}>
          <i className={cn("fas fa-chevron-right text-2xs transition-transform duration-150 motion-reduce:transition-none", open && "rotate-90")} aria-hidden />
        </button>
        <p className="min-w-0 flex-1 break-words text-body font-medium text-ink">
          <span id={`${id}-text`} className={cn("group-hover:text-accent", COLOUR_TRANSITION)}>{text}</span>
          <span className="whitespace-nowrap">{cites}</span>
        </p>
        {shown.length > 0 && (
          <p className="max-w-[45%] shrink-0 pt-px text-right text-2xs text-ink-quiet">
            {shown.map((tag, at) => <Fragment key={at}>{at > 0 && " · "}{tag}</Fragment>)}
          </p>
        )}
      </div>
      <div id={`${id}-more`} hidden={!open} className="space-y-2 break-words pb-3 pl-6 text-small text-ink">{children}</div>
    </li>
  );
}

function TeamLinks({ matches }: { matches: Match[] }) {
  if (matches.length === 0) return null;
  return (
    <ul aria-label="Teams" className="space-y-1">
      {matches.map(({ proposal }) => (
        <li key={proposal.id}>
          <Link to={teamAddress(proposal.id)} className={cn("rounded-control font-medium text-accent underline decoration-accent/40 underline-offset-2 hover:decoration-accent", FOCUS_RING)}>
            {proposal.title}
          </Link>
        </li>
      ))}
    </ul>
  );
}

export const teamAddress = (id: number) => `?team=${id}`;
