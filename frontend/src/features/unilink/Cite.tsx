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

/** A sentence's number, drawn as Ask IRIS draws one. It goes to the sentence. */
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
        "relative z-10 mx-0.5 rounded-control px-0.5 align-super text-[0.72em] font-semibold leading-none tabular-nums text-accent",
        "after:absolute after:-inset-x-1 after:-inset-y-2 after:content-['']",
        "decoration-accent/50 underline-offset-2 transition-colors duration-150 hover:bg-action/[0.07] hover:underline focus-visible:underline motion-reduce:transition-none",
        active === number && "bg-action/[0.07] underline",
      )}
    >
      {number}
    </button>
  );
}

/** The sentence itself, with its number. Nothing is drawn for an empty one. */
export function Quoted({ owner, quote }: { owner: Owner; quote: string }) {
  if (!quote) return null;
  return (
    <blockquote className="break-words text-small text-ink">
      “{quote}”<Cite owner={owner} quote={quote} />
    </blockquote>
  );
}
