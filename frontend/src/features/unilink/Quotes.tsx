/** One sentence, word for word. Nothing is drawn for an empty one. */
export function Quote({ who, children }: { who: string; children: string }) {
  if (!children) return null;
  return (
    <figure className="min-w-0">
      <figcaption className="text-small font-medium text-ink-quiet">{who}</figcaption>
      <blockquote className="mt-0.5 break-words text-body text-ink">“{children}”</blockquote>
    </figure>
  );
}

/** Two sentences beside each other, one under the other where there is no room. */
export function QuotePair({ yours, yourLabel = "You wrote", theirs, theirLabel }: {
  yours: string;
  yourLabel?: string;
  theirs: string;
  theirLabel: string;
}) {
  return (
    <div className="grid gap-x-8 gap-y-3 rounded-card bg-disabled-surface px-4 py-3 grid-cols-[repeat(auto-fit,minmax(min(16rem,100%),1fr))]">
      <Quote who={yourLabel}>{yours}</Quote>
      <Quote who={theirLabel}>{theirs}</Quote>
    </div>
  );
}
