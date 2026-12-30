import { forwardRef, type ReactNode, type RefObject } from "react";

import { FOCUS_RING } from "@/components/ui/interaction";
import { ProposalStatusLabel } from "@/features/discover/ProposalCard";
import { cn } from "@/lib/utils";
import type { Submission } from "@/types/unilink";

import { cutAt, type Shown } from "./sources";
import { submissionName } from "./words";

interface Doc {
  /** Where it stands, under its details. */
  status: ReactNode;
  title: string;
  people: string[];
  adviser: string;
  tags: string[];
  text: string;
  /** Only on your own typed proposal. */
  details?: { have: string; need: string };
}

const list = (text: string) => (text ?? "").split(/[,;]/).map((one) => one.trim()).filter(Boolean);

/** One shape for your proposal, another team's and a published paper. */
export function docOf(submission: Submission, shown: Shown, line: string, teams = 0): Doc {
  if (shown.kind === "team") {
    const { proposal } = shown.match;
    return {
      status: <ProposalStatusLabel proposal={proposal} />, title: proposal.title, people: proposal.authors ?? [], adviser: "",
      tags: [proposal.classification_name].filter(Boolean) as string[], text: proposal.abstract ?? "",
    };
  }
  if (shown.kind === "paper") {
    const { paper } = shown.found;
    return {
      status: <span className="text-ink-quiet"><i className="fas fa-book-open mr-1.5 text-2xs" aria-hidden />Published paper</span>, title: paper.title, people: paper.authors ?? [], adviser: "",
      tags: [paper.classification_name, paper.year && String(paper.year)].filter(Boolean) as string[], text: paper.abstract ?? "",
    };
  }
  // Found teams are a jump away; any other state is said as it is.
  const status = (
    <span role="status" className="text-ink-quiet">
      {teams > 0 ? (
        <a href="#unilink-teams" className={cn("inline-flex items-center gap-1.5 rounded-control font-semibold text-accent underline decoration-accent/40 underline-offset-2 hover:decoration-accent", FOCUS_RING)}>
          {line}<i className="fas fa-arrow-down text-2xs" aria-hidden />
        </a>
      ) : line}
    </span>
  );
  const own = submission.proposal;
  if (own) {
    return {
      status, title: own.title, people: own.authors ?? [], adviser: own.adviser ?? "",
      tags: [own.classification_name].filter(Boolean), text: own.abstract ?? "",
    };
  }
  return {
    status, title: submissionName(submission), people: list(submission.proponents), adviser: submission.adviser ?? "",
    tags: list(submission.keywords), text: submission.text, details: { have: submission.have ?? "", need: submission.need ?? "" },
  };
}

const HEADING = "font-display text-title font-semibold text-ink";
const EXCHANGE = [
  { name: "have", label: "You can offer", icon: "fa-hand-holding" },
  { name: "need", label: "You're looking for", icon: "fa-magnifying-glass" },
] as const;
const BODY = "whitespace-pre-line break-words text-base leading-7 text-ink";

interface ProposalViewProps {
  doc: Doc;
  /** The sentence a number points to, when it is in this text. */
  cited: string | null;
  markRef: RefObject<HTMLElement>;
  onReturn: () => void;
}

/** A proposal or a paper, in its own words. Nothing here is written by AI. */
export const ProposalView = forwardRef<HTMLHeadingElement, ProposalViewProps>(function ProposalView({ doc, cited, markRef, onReturn }, title) {
  const blocks = { text: doc.text, have: doc.details?.have ?? "", need: doc.details?.need ?? "" };
  const place = cited ? (Object.keys(blocks) as (keyof typeof blocks)[]).find((name) => cutAt(blocks[name], cited)) : undefined;

  const mark = (words: string) => (
    <>
      <mark ref={markRef} tabIndex={-1} className="bg-accent/25 text-ink focus:outline-none">{words}</mark>
      <button type="button" onClick={onReturn}
        className={cn("sr-only focus:not-sr-only focus:ml-2 focus:rounded-full focus:bg-action focus:px-3 focus:py-1 focus:text-small focus:font-semibold focus:text-action-ink", FOCUS_RING)}>
        Back to the summary
      </button>
    </>
  );
  const words = (name: keyof typeof blocks): ReactNode => {
    const cut = place === name && cited ? cutAt(blocks[name], cited) : null;
    return cut ? <>{cut[0]}{mark(cut[1])}{cut[2]}</> : blocks[name];
  };

  // One point a sentence, so a short list reads as one; a cited sentence keeps its mark.
  const points = (name: "have" | "need"): ReactNode[] => {
    const text = blocks[name];
    const cut = place === name && cited ? cutAt(text, cited) : null;
    const sentences = text.split(/(?<=[.!?])\s+|\n+/).map((one) => one.trim()).filter(Boolean);
    if (!cut) return sentences;
    const inOne = sentences.findIndex((one) => cutAt(one, cited!));
    if (inOne < 0) return [words(name)];
    return sentences.map((one, at) => {
      if (at !== inOne) return one;
      const [before, hit, after] = cutAt(one, cited!)!;
      return <>{before}{mark(hit)}{after}</>;
    });
  };

  return (
    <>
      <header>
        <h1 ref={title} tabIndex={-1} className="text-balance break-words font-display text-title font-semibold text-ink focus:outline-none sm:text-display">
          {doc.title}
        </h1>
        {(doc.people.length > 0 || doc.adviser) && (
          <ul aria-label="People" className="mt-3 flex flex-wrap gap-2">
            {doc.people.map((name, at) => <Person key={`${name}-${at}`} name={name} />)}
            {doc.adviser && <Person name={doc.adviser} adviser />}
          </ul>
        )}
        {doc.tags.length > 0 && (
          <ul aria-label="Area and keywords" className="mt-3 flex flex-wrap gap-1.5">
            {doc.tags.map((tag) => <li key={tag} className="break-words rounded-control bg-disabled-surface px-2 py-0.5 text-small text-ink-quiet">{tag}</li>)}
          </ul>
        )}
        {doc.status && <div className="mt-4 text-small">{doc.status}</div>}
      </header>
      <section aria-labelledby="unilink-abstract" className="mt-6 border-t border-divider pt-5">
        <h2 id="unilink-abstract" className={HEADING}>Abstract</h2>
        <p className={cn("text-justified mt-2", BODY)}>{doc.text ? words("text") : "There is no abstract."}</p>
        {/* Some cited words, such as a paper's closing lines, aren't in what is shown here. */}
        {cited && !place && (
          <p className={cn("mt-4 border-t border-divider pt-4", BODY)}>
            <span className="block text-small text-ink-quiet">The cited words, from outside the text above:</span>“{mark(cited)}”
          </p>
        )}
      </section>
      {(blocks.have || blocks.need) && (
        <section aria-labelledby="unilink-exchange" className="mt-6 border-t border-divider pt-5">
          <h2 id="unilink-exchange" className={HEADING}>What you bring and look for</h2>
          <p className="mt-1 text-small text-ink-quiet">In your own words. UniLink matches these against other teams.</p>
          <div className="mt-3 grid gap-3">
            {EXCHANGE.filter(({ name }) => blocks[name]).map(({ name, label, icon }) => (
              <div key={name} role="group" aria-label={label} className="min-w-0 rounded-card border border-divider bg-surface p-4">
                <p className="flex items-center gap-2 text-small font-semibold text-ink">
                  <span aria-hidden className={cn("flex h-7 w-7 items-center justify-center rounded-full",
                    name === "need" ? "bg-accent/10 text-accent" : "bg-disabled-surface text-ink-quiet")}><i className={`fas ${icon} text-2xs`} /></span>
                  {label}
                </p>
                <ul className="mt-2 space-y-1.5">
                  {points(name).map((point, at) => (
                    <li key={at} className="flex gap-2.5 break-words text-body text-ink">
                      <span aria-hidden className="mt-[0.7rem] h-1 w-1 shrink-0 rounded-full bg-ink-quiet" />
                      <span className="min-w-0">{point}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}
    </>
  );
});

const initials = (name: string) => name.split(/\s+/).map((word) => word[0]).filter((letter) => /\p{L}/u.test(letter ?? "")).slice(0, 2).join("").toUpperCase();

function Person({ name, adviser = false }: { name: string; adviser?: boolean }) {
  return (
    <li className="flex min-h-9 min-w-0 items-center gap-2 rounded-full bg-disabled-surface py-1 pl-1 pr-3 text-body font-medium text-ink">
      <span aria-hidden className={cn("flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-2xs font-semibold",
        adviser ? "bg-surface text-ink ring-1 ring-field" : "bg-action text-action-ink")}>{initials(name)}</span>
      <span className="min-w-0 break-words">{name}{adviser && <span className="font-normal text-ink-quiet"> · Adviser</span>}</span>
    </li>
  );
}
