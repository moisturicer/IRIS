import { Component, type ReactNode } from "react";
import { SELECTED_SEGMENT } from "@/components/ui/highlightRoles";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";

/** What a chart of counts and a chart of a paper's values share (IR-1441, IR-1450). */
export function Segments<T extends string>({ name, value, options, onChange }: {
  name: string; value: T; options: readonly { value: T; label: string; icon?: string }[]; onChange: (value: T) => void;
}) {
  return (
    <div role="group" aria-label={name} className="inline-flex rounded-control bg-disabled-surface p-0.5">
      {options.map((option) => (
        <button key={option.value} type="button" aria-pressed={value === option.value} onClick={() => onChange(option.value)}
          className={cn("inline-flex min-h-8 items-center justify-center gap-1.5 rounded-control px-2.5 text-small font-medium touch:min-h-11 touch:min-w-11",
            COLOUR_TRANSITION, FOCUS_RING, value === option.value ? SELECTED_SEGMENT : "text-ink-quiet hover:bg-selected")}>
          {option.icon && <i aria-hidden className={cn("fas text-label", option.icon)} />}
          <span className={option.icon && "sr-only reading-split:not-sr-only"}>{option.label}</span>
        </button>
      ))}
    </div>
  );
}

/** The table stands in for a chart that could not be loaded or drawn. */
export class PlotBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? this.props.fallback : this.props.children; }
}
