/** What the sidebar says about a proposal, a team or a paper. Each line is short, and opens for the rest (IR-1469). */
import { Fragment, useId, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";

import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import type { Match, MatchPair, PaperFound, Submission } from "@/types/unilink";

import { Cite, Quoted } from "./Cite";
import { MoreToConsider } from "./MoreToConsider";
import { MINE, offered, paperKey, pairName, planOf, strongest, teamKey, wanted, type PlanItem } from "./sources";
import { KindTag, type Fit, type Kind } from "./KindTag";
import { aboutPaper, capital, withoutArticle, type Draft } from "./words";

/** What has no team yet comes first: the cards beside it already show the rest, which is one press away. */
export function PlanSummary({ submission, onAdd }: { submission: Submission; onAdd?: (change: (draft: Draft) => Draft) => void }) {
  const { missing, met } = planOf(submission);
  const more = submission.more ?? [];
  const row = ({ kind, item, matches }: PlanItem) => (
    <Line key={`${kind}${item.id}`} kind={kind} text={capital(withoutArticle(item.text))} cites={<Cite owner={MINE} quote={item.quote} />}
      tags={[kind === "need" && "importance" in item && item.importance === "critical" && <span key="k" className="font-semibold text-ink">Key</span>,
        matches.length > 0 && (matches.length === 1 ? "1 team" : `${matches.length} teams`)]}>
      {"plain" in item && item.plain && <p className="text-ink-quiet">{item.plain}</p>}
      <Quoted owner={MINE} quote={item.quote} />
      <TeamLinks matches={matches} />
    </Line>
  );
  const title = submission.state === "done" && submission.matches ? "No team yet" : "Your needs and offers";

  return (
    <>
      {missing.length + met.length === 0 ? (
        <Part title="Your needs and offers"><p className="py-2 text-body text-ink-quiet">Nothing clear yet. Say what you need, then search again.</p></Part>
      ) : missing.length > 0 && (
        <Part title={title}><Lines label={title}>{missing.map(row)}</Lines></Part>
      )}
      {met.length > 0 && <TeamFound alone={missing.length === 0}>{met.map(row)}</TeamFound>}
      {more.length > 0 && <MoreToConsider items={more} onAdd={onAdd} />}
    </>
  );
}

/** What a team may fit, folded unless it is all there is. No number: it would read as a count of teams. */
function TeamFound({ alone, children }: { alone: boolean; children: ReactNode }) {
  const [open, setOpen] = useState(alone);
  const id = useId();
  return (
    <section className={cn(!alone && "mt-4 border-t border-divider pt-1")}>
      <h3>
        <button type="button" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}
          className={cn("flex min-h-11 w-full items-center gap-2 rounded-control text-left text-small font-semibold text-ink hover:text-accent", COLOUR_TRANSITION, FOCUS_RING)}>
          <span className="flex-1">With a possible team</span>
          <i className={cn("fas fa-chevron-down text-2xs text-ink-quiet transition-transform duration-150 motion-reduce:transition-none", open && "rotate-180")} aria-hidden />
        </button>
      </h3>
      <div id={id} hidden={!open}><Lines label="With a possible team">{children}</Lines></div>
    </section>
  );
}

/** Where one team meets your proposal. What they want is in their own words only (ADR-082 §8). */
export function TeamSummary({ submission, match }: { submission: Submission; match: Match }) {
  const owner = teamKey(match);
  const pairs = [...strongest(offered(match)), ...wanted(match)];
  const line = (pair: MatchPair, at: number) => (
    <Line key={`${pair.direction}-${pair.item}-${pair.their_quote}`} kind={pair.direction === "they_offer" ? "need" : "offer"} fit={pair.verdict} text={pairName(submission, pair)}
      startOpen={at === 0}
      cites={<><Cite owner={owner} quote={pair.their_quote} /><Cite owner={MINE} quote={pair.your_quote} /></>}
      tags={[pair.concern && <span key="v" className="font-semibold text-attention">Verify</span>]} hideTagsOpen>
      {pair.reason && <p className="text-ink-quiet">{pair.reason}</p>}
      {pair.concern && (
        <p className="flex items-start gap-2 rounded-control bg-review-wash px-3 py-2 text-ink">
          <i className="fas fa-triangle-exclamation mt-1 text-2xs text-review" aria-hidden /><span><strong className="font-semibold">Verify:</strong> {pair.concern}</span>
        </p>
      )}
      <Quoted owner={owner} quote={pair.their_quote} />
      <Quoted owner={MINE} quote={pair.your_quote} />
    </Line>
  );
  return (
    <Part title="Matched on">
      <Lines label="Matched on">{pairs.map(line)}</Lines>
    </Part>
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
      <h3 className="text-small font-semibold text-ink">{title}</h3>
      {children}
    </section>
  );
}

function Lines({ label, children }: { label: string; children: ReactNode }) {
  return <ul aria-label={label} className="mt-1 divide-y divide-divider/70">{children}</ul>;
}

/** A name whose last word stays with its numbers, so a number never starts a line by itself. */
function Named({ id, text, strong, children }: { id: string; text: string; strong: boolean; children: ReactNode }) {
  const cut = text.lastIndexOf(" ") + 1;
  const look = cn("group-hover:text-accent", strong && "font-medium", COLOUR_TRANSITION);
  return (
    <p className="break-words text-body text-ink">
      <span id={`${id}-text`} className={look}>{text.slice(0, cut)}</span>
      <span className={cn(text.length - cut < 20 && "whitespace-nowrap")}><span id={`${id}-last`} className={look}>{text.slice(cut)}</span>{children}</span>
    </p>
  );
}

/** One row: what kind, what, its numbers, and a few words under it. The whole row opens it; the numbers stay their own buttons. */
function Line({ kind, fit, text, cites, tags, startOpen = false, hideTagsOpen = false, children }: {
  kind: Kind; fit?: Fit; text: string; cites: ReactNode; tags: ReactNode[]; startOpen?: boolean; /** What is inside says it again. */ hideTagsOpen?: boolean; children: ReactNode;
}) {
  const [open, setOpen] = useState(startOpen);
  const id = useId();
  const shown = open && hideTagsOpen ? [] : tags.filter(Boolean);
  return (
    <li>
      <div className={cn("group relative flex min-h-11 items-start gap-2.5 py-2.5", fit && "flex-wrap gap-y-1 pr-6")}>
        <button type="button" aria-expanded={open} aria-controls={`${id}-more`} aria-labelledby={`${id}-kind ${id}-text ${id}-last`} onClick={() => setOpen(!open)}
          className={cn("mt-px shrink-0 text-left after:absolute after:inset-0 after:rounded-control after:content-['']",
            "focus-visible:outline-none focus-visible:after:ring-2 focus-visible:after:ring-focus")}>
          <span className={cn("block", !fit && "w-11")}><KindTag kind={kind} id={`${id}-kind`} fit={fit} /></span>
        </button>
        <div className={cn("min-w-0 flex-1", fit && "basis-full")}>
          {/* Open, the sentences below carry the numbers. */}
          <Named id={id} text={text} strong={open}>{!open && cites}</Named>
          {shown.length > 0 && (
            <p className="text-small text-ink-quiet">
              {shown.map((tag, at) => <Fragment key={at}>{at > 0 && " · "}{tag}</Fragment>)}
            </p>
          )}
        </div>
        <i className={cn("fas fa-chevron-down mt-1.5 text-2xs text-ink-quiet transition-transform duration-150 motion-reduce:transition-none", fit && "absolute right-0 top-2.5", open && "rotate-180")} aria-hidden />
      </div>
      <div id={`${id}-more`} hidden={!open} className="mb-3 space-y-2.5 break-words text-small text-ink">{children}</div>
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
