import { createContext, useContext } from "react";

import { cn } from "@/lib/utils";

import { MINE, type Owner, type Source } from "./sources";

interface Citations {
  sources: Source[];
  /** The number being followed, if any. */
  active: number | null;
  follow: (number: number, from: HTMLElement) => void;
}

export const CitationsContext = createContext<Citations>({ sources: [], active: null, follow: () => undefined });

const whose = (owner: Owner) => (owner === MINE ? "your proposal" : owner.startsWith("paper") ? "the paper" : "their proposal");

/** A sentence's number, as a small round badge. It goes to the sentence. */
export function Cite({ owner, quote }: { owner: Owner; quote: string }) {
  const { sources, active, follow } = useContext(CitationsContext);
  const number = sources.findIndex((source) => source.owner === owner && source.quote === quote) + 1;
  if (!number) return null;
  return (
    <button
      type="button"
      aria-label={`Source ${number}, ${whose(owner)}: ${quote}`}
      title={quote}
      onClick={(event) => follow(number, event.currentTarget)}
      className={cn(
        "relative z-10 ml-1 inline-flex h-5 min-w-5 -translate-y-px items-center justify-center rounded-full px-1 align-middle",
        "text-label font-semibold leading-none tabular-nums transition-colors duration-150 motion-reduce:transition-none",
        "after:absolute after:-inset-1.5 after:content-[''] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-focus",
        active === number ? "bg-accent text-action-ink" : "bg-accent/10 text-accent hover:bg-accent/20",
      )}
    >
      {number}
    </button>
  );
}

/** The sentence itself under who wrote it, with its number. Nothing is drawn for an empty one. */
export function Quoted({ owner, quote, label }: { owner: Owner; quote: string; label?: string }) {
  if (!quote) return null;
  const mine = owner === MINE;
  return (
    <figure className="rounded-control border border-divider bg-surface px-3 py-2.5">
      <figcaption className="flex items-center gap-1.5 text-2xs font-semibold text-ink-quiet">
        <i className={cn("fas text-label", mine ? "fa-user" : owner.startsWith("paper") ? "fa-book-open" : "fa-users")} aria-hidden />
        <span className="min-w-0 break-words">{label ?? (mine ? "Your proposal" : owner.startsWith("paper") ? "The paper" : "Their proposal")}</span>
        <span className="ml-auto shrink-0"><Cite owner={owner} quote={quote} /></span>
      </figcaption>
      <blockquote className="mt-1 break-words text-small leading-6 text-ink">{quote}</blockquote>
    </figure>
  );
}
