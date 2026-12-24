/** What a proposal's page is showing, and the sentences its summary cites (IR-1469). */
import type { Gap, Match, MatchPair, PaperFound, Submission } from "@/types/unilink";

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

/** Teams of a shape this page can read, those that may have something first. */
export function teamsOf(submission: Submission): Match[] {
  const known = (submission.matches ?? []).filter((match) => match.proposal && Array.isArray(match.pairs));
  return [...known.filter((match) => offered(match).length > 0), ...known.filter((match) => offered(match).length === 0)];
}
export const papersOf = (submission: Submission): PaperFound[] => (submission.papers ?? []).filter((found) => found.paper);

/** What the plan depends on, first. */
export const needsOf = (submission: Submission): Gap[] =>
  [...(submission.gaps ?? [])].sort((a, b) => Number(b.importance === "critical") - Number(a.importance === "critical"));

/** The sentences one summary cites, in the order it shows them. One sentence keeps one number. */
export function sourcesOf(submission: Submission, shown: Shown): Source[] {
  const all: Source[] = [];
  const add = (owner: Owner, quote: string) => {
    if (quote && !all.some((source) => source.owner === owner && source.quote === quote)) all.push({ owner, quote });
  };
  if (shown.kind === "team") {
    for (const pair of [...offered(shown.match), ...wanted(shown.match)]) {
      add(shown.owner, pair.their_quote);
      add(MINE, pair.your_quote);
    }
  } else if (shown.kind === "paper") {
    add(shown.owner, shown.found.paper_quote);
    add(MINE, shown.found.project_quote);
  } else {
    for (const item of [...needsOf(submission), ...(submission.offers ?? []), ...(submission.more ?? [])]) add(MINE, item.quote);
  }
  return all;
}

/** A text cut around a quote. Line breaks and runs of spaces don't count as a difference. */
export function cutAt(text: string, quote: string): [string, string, string] | null {
  const words = quote.trim().split(/\s+/).map((word) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const hit = words[0] ? new RegExp(words.join("\\s+")).exec(text) : null;
  return hit && [text.slice(0, hit.index), hit[0], text.slice(hit.index + hit[0].length)];
}
