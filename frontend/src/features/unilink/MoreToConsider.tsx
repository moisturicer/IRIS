import { useId, useState } from "react";

import { Button } from "@/components/ui/Button";
import type { Consideration } from "@/types/unilink";

import { Quote } from "./Quotes";
import { Part } from "./Results";
import { typeLabel } from "./words";

const FIRST = 5;

/** Looser ideas, for the reader alone. None is left out for being generic (ADR-082 decision 4). */
export function MoreToConsider({ items }: { items: Consideration[] }) {
  const [all, setAll] = useState(false);
  const listId = useId();
  return (
    <Part id="unilink-more" title="More to consider"
      intro="Looser ideas that may not apply to you. They weren't used to find teams, and no other team sees them.">
      <ul id={listId} aria-labelledby="unilink-more" className="divide-y divide-divider">
        {(all ? items : items.slice(0, FIRST)).map((item) => (
          <li key={item.id} className="space-y-1 py-3 first:pt-0 last:pb-0">
            <p className="break-words text-body font-medium text-ink">
              {item.kind === "offer" ? `You may be able to offer: ${item.text}` : item.question || item.text}
            </p>
            <Backing item={item} />
          </li>
        ))}
      </ul>
      {items.length > FIRST && (
        <Button type="button" variant="outline" className="mt-4" aria-expanded={all} aria-controls={listId} onClick={() => setAll(!all)}>
          {all ? "Show fewer" : `Show all ${items.length}`}
        </Button>
      )}
    </Part>
  );
}

/** What an idea rests on, strongest first. */
function Backing({ item }: { item: Consideration }) {
  const type = typeLabel(item.type);
  const lead = type ? `${type} · ` : "";
  const titles = (item.seen_in ?? []).map((project) => project.title);
  if (titles.length > 0) {
    return <p className="break-words text-small text-ink-quiet">{lead}Seen in similar projects: {titles.join("; ")}</p>;
  }
  if (item.found_by === "similar") return <p className="text-small text-ink-quiet">{lead}Similar projects usually need this</p>;
  if (item.quote) return <Quote who={`${lead}You wrote`}>{item.quote}</Quote>;
  return <p className="text-small text-ink-quiet">{lead}Common to most projects</p>;
}
