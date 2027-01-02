/** What a proposal's page is showing, and the sentences its summary cites (IR-1469). */
import type { Gap, Match, MatchPair, Offer, PaperFound, Submission } from "@/types/unilink";

import { capital, withoutArticle } from "./words";

/** Whose words: `mine`, `team-40` or `paper-70`. */
export type Owner = string;
export const MINE: Owner = "mine";
export const teamKey = (match: Match): Owner => `team-${match.proposal.id}`;
export const paperKey = (found: PaperFound): Owner => `paper-${found.paper.id}`;

export interface Source { owner: Owner; quote: string }

export type Shown =
  | { kind: "mine"; owner: Owner }
  | { kind: "team"; owner: Owner; match: Match }
  | { kind: "paper"; owner: Owner; found: PaperFound };

/** The same pair can be sent twice; it is shown once. */
const once = (pairs: MatchPair[]) =>
  pairs.filter((pair, at) => pairs.findIndex((one) => one.item === pair.item && one.their_quote === pair.their_quote) === at);

export const offered = (match: Match) => once(match.pairs.filter((pair) => pair.direction === "they_offer"));
export const wanted = (match: Match) => once(match.pairs.filter((pair) => pair.direction === "they_need"));

/** What a pair is about, in your own terms: your need or your offer. */
export function pairName(submission: Submission, pair: MatchPair): string {
  const mine = pair.direction === "they_offer" ? submission.gaps : submission.offers;
  const text = mine?.find((item) => item.id === pair.item)?.text;
  return text ? capital(withoutArticle(text)) : pair.direction === "they_offer" ? "Something you need" : "Something you offer";
}

/** The pairs a card or a summary names, the strongest first. */
export const strongest = (pairs: MatchPair[]) => [...pairs].sort((a, b) => Number(a.verdict === "partial") - Number(b.verdict === "partial"));

/** Teams of a shape this page can read, those that may have something first. */
export function teamsOf(submission: Submission): Match[] {
  const known = (submission.matches ?? []).filter((match) => match.proposal && Array.isArray(match.pairs));
  return [...known.filter((match) => offered(match).length > 0), ...known.filter((match) => offered(match).length === 0)];
}
export const papersOf = (submission: Submission): PaperFound[] => (submission.papers ?? []).filter((found) => found.paper);

/** What the plan depends on, first. */
export const needsOf = (submission: Submission): Gap[] =>
  [...(submission.gaps ?? [])].sort((a, b) => Number(b.importance === "critical") - Number(a.importance === "critical"));

export interface PlanItem { kind: "need" | "offer"; item: Gap | Offer; matches: Match[] }

/** Your needs, then your offers, parted by whether a team fits. A search that hasn't finished can't say what has none. */
export function planOf(submission: Submission): { missing: PlanItem[]; met: PlanItem[] } {
  const teams = teamsOf(submission);
  const all: PlanItem[] = [
    ...needsOf(submission).map((item) => ({ kind: "need" as const, item, matches: teams.filter((match) => offered(match).some((pair) => pair.item === item.id)) })),
    ...(submission.offers ?? []).map((item) => ({ kind: "offer" as const, item, matches: teams.filter((match) => wanted(match).some((pair) => pair.item === item.id)) })),
  ];
  if (submission.state !== "done") return { missing: all, met: [] };
  return { missing: all.filter((one) => one.matches.length === 0), met: all.filter((one) => one.matches.length > 0) };
}

/** The sentences one summary cites, in the order it shows them. One sentence keeps one number. */
export function sourcesOf(submission: Submission, shown: Shown): Source[] {
  const all: Source[] = [];
  const add = (owner: Owner, quote: string) => {
    if (quote && !all.some((source) => source.owner === owner && source.quote === quote)) all.push({ owner, quote });
  };
  if (shown.kind === "team") {
    for (const pair of [...strongest(offered(shown.match)), ...wanted(shown.match)]) {
      add(shown.owner, pair.their_quote);
      add(MINE, pair.your_quote);
    }
  } else if (shown.kind === "paper") {
    add(shown.owner, shown.found.paper_quote);
    add(MINE, shown.found.project_quote);
  } else {
    const { missing, met } = planOf(submission);
    for (const item of [...[...missing, ...met].map((one) => one.item), ...(submission.more ?? [])]) add(MINE, item.quote);
  }
  return all;
}

/** A text cut around a quote. Line breaks and runs of spaces don't count as a difference. */
export function cutAt(text: string, quote: string): [string, string, string] | null {
  const words = quote.trim().split(/\s+/).map((word) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const hit = words[0] ? new RegExp(words.join("\\s+")).exec(text) : null;
  return hit && [text.slice(0, hit.index), hit[0], text.slice(hit.index + hit[0].length)];
}
