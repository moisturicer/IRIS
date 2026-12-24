interface DiscoverResultsHeaderProps {
  count: number | null;
}

/** The live result count (IR-1082), a polite live region. Silent over an empty list. */
export function DiscoverResultsHeader({ count }: DiscoverResultsHeaderProps) {
  return (
    <div role="group" aria-label="Results" className="mt-3 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
      <p role="status" className="text-small text-ink-quiet">
        {count ? <><b className="font-semibold text-ink tabular-nums">{count}</b> {count === 1 ? "paper" : "papers"}</> : null}
      </p>
    </div>
  );
}
