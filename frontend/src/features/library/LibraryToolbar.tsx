import { SearchGlyph } from "@/components/brand/IrisBrand";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";

/** My Library's search field (IR-1324): no outline until focused, at the owner's direction. */
export function LibrarySearch({ label, value, onChange, placeholder = "Search by title or author", className }: {
  label:        string;
  value:        string;
  onChange:     (value: string) => void;
  placeholder?: string;
  className?:   string;
}) {
  return (
    <label className={cn("relative block min-w-0 flex-1", className)}>
      <span className="sr-only">{label}</span>
      <SearchGlyph className="pointer-events-none absolute left-3.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-quiet" />
      <input
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full rounded-control border border-transparent bg-disabled-surface py-2 pl-10 pr-3 text-body placeholder:text-ink-quiet hover:bg-selected/70 focus:border-focus focus:bg-surface focus:outline-none focus:ring-2 focus:ring-focus/20"
      />
    </label>
  );
}

/** A group of toggle buttons. On a phone the row scrolls rather than wraps (IR-1324). */
export function UnderlineFilters<T extends string>({ label, options, value, onChange, className }: {
  label:      string;
  options:    { value: T; label: string }[];
  value:      T | null;
  onChange:   (value: T) => void;
  className?: string;
}) {
  return (
    <div role="group" aria-label={label} className={cn("flex gap-6 overflow-x-auto border-b border-divider/70 scrollbar-none", className)}>
      {options.map((option) => {
        const on = option.value === value;
        return (
          <button
            key={option.value}
            type="button"
            aria-pressed={on}
            onClick={() => onChange(option.value)}
            className={cn(
              "min-h-10 shrink-0 whitespace-nowrap border-b-2 px-0.5 text-small font-semibold",
              COLOUR_TRANSITION,
              FOCUS_RING,
              on ? "border-action-line text-accent" : "border-transparent text-ink-quiet hover:text-ink",
            )}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}
