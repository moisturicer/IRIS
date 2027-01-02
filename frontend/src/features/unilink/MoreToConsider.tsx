import { useId, useState } from "react";

import { Button } from "@/components/ui/Button";
import { CHECKBOX } from "@/components/ui/fieldClasses";
import { FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import type { Consideration } from "@/types/unilink";

import { Cite } from "./Cite";
import { MINE } from "./sources";
import { withIdeas, type Draft } from "./words";

interface MoreToConsiderProps {
  items: Consideration[];
  /** Opens the form with the chosen ideas added. Not for a Proposal in IRIS, which has no such fields. */
  onAdd?: (change: (draft: Draft) => Draft) => void;
}

/** Looser ideas, for the reader alone. None is left out for being generic (ADR-082 decision 4). */
export function MoreToConsider({ items, onAdd }: MoreToConsiderProps) {
  const [open, setOpen] = useState(false);
  const [chosen, setChosen] = useState<number[]>([]);
  const id = useId();
  const picked = (kind: Consideration["kind"]) => items.filter((item) => item.kind === kind && chosen.includes(item.id)).map((item) => item.text);
  const toggle = (item: number) => setChosen((now) => (now.includes(item) ? now.filter((one) => one !== item) : [...now, item]));

  return (
    <section className={cn("mt-6 rounded-control border border-dashed border-field px-3", open ? "pb-3" : "pb-1")}>
      <h3>
        <button type="button" id={id} aria-expanded={open} aria-controls={`${id}-ideas`} onClick={() => setOpen(!open)}
          className={cn("flex min-h-11 w-full items-center gap-2 rounded-control text-left text-small font-semibold text-ink-quiet hover:text-ink", FOCUS_RING)}>
          <i className="fas fa-lightbulb w-4 text-small" aria-hidden />
          <span className="flex-1">More to consider ({items.length})</span>
          <i className={cn("fas fa-chevron-down text-2xs transition-transform duration-150 motion-reduce:transition-none", open && "rotate-180")} aria-hidden />
        </button>
      </h3>
      <div id={`${id}-ideas`} hidden={!open}>
        <p className="pl-6 text-small text-ink-quiet">Looser ideas that may not apply. No team was found from them.</p>
        <ul aria-labelledby={id} className="mt-1 divide-y divide-divider/70 pl-6">
          {items.map((item) => (
            <li key={item.id} className="flex items-start gap-1 py-2.5">
              {onAdd ? (
                <label className="flex min-w-0 flex-1 cursor-pointer items-start gap-2.5">
                  <input type="checkbox" className={`${CHECKBOX} mt-0.5 shrink-0`} checked={chosen.includes(item.id)} onChange={() => toggle(item.id)} />
                  <Idea item={item} />
                </label>
              ) : <Idea item={item} />}
              <Cite owner={MINE} quote={item.quote} />
            </li>
          ))}
        </ul>
        {onAdd && (
          <Button type="button" variant="outline" className="ml-6 mt-2" disabled={chosen.length === 0}
            onClick={() => onAdd((draft) => withIdeas(draft, picked("need"), picked("offer")))}>
            Add to your proposal
          </Button>
        )}
      </div>
    </section>
  );
}

function Idea({ item }: { item: Consideration }) {
  return (
    <span className="min-w-0 flex-1 break-words text-small text-ink">
      {item.kind === "offer" ? `Could you offer ${item.text.replace(/^(An?|The) /, (article) => article.toLowerCase())}?` : item.question || item.text}
      <span className="block text-2xs text-ink-quiet">{backing(item)}</span>
    </span>
  );
}

/** What an idea rests on, strongest first. */
function backing(item: Consideration): string {
  const titles = (item.seen_in ?? []).map((project) => project.title);
  if (titles.length > 0) return `Seen in ${titles.join("; ")}`;
  if (item.found_by === "similar") return "Similar projects usually need this";
  return item.quote ? "Guessed from your text" : "Common to most projects";
}
