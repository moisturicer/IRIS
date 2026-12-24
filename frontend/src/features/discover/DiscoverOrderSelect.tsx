import { useId } from "react";

import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import { ORDER_OPTIONS, type DiscoverOrder } from "./discoverQuery";

interface DiscoverOrderSelectProps {
  value: DiscoverOrder;
  onChange: (next: DiscoverOrder) => void;
}

/**
 * The one order control (IR-1187). Always shown, even over an empty list: an empty Best is left by choosing
 * another order here.
 */
export function DiscoverOrderSelect({ value, onChange }: DiscoverOrderSelectProps) {
  const id = useId();
  return (
    <div className="flex min-w-0 flex-1 items-center gap-2 sm:flex-initial">
      <label htmlFor={id} className="sr-only text-small font-medium text-ink-quiet sm:not-sr-only">Sort</label>
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value as DiscoverOrder)}
        className={cn("h-11 min-w-0 flex-1 rounded-control border border-field bg-surface px-2 text-small font-medium text-ink hover:border-field sm:flex-initial sm:px-3", COLOUR_TRANSITION, FOCUS_RING)}
      >
        {ORDER_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
    </div>
  );
}
