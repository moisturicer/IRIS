/**
 * The one determinate progress bar (IR-471), so uploads cannot drift in how they clamp, round, name or
 * animate. The caller sizes it.
 */
import { forwardRef } from "react";

import { cn } from "@/lib/utils";

/** Progress as a whole percentage between 0 and 100, as the bar reports it. */
export function toPercent(progress: number): number {
  return Math.min(100, Math.max(0, Math.round(progress)));
}

interface ProgressBarProps {
  label:     string;
  progress:  number;
  /** Size and track colour, e.g. "h-1.5 w-20 bg-selected". */
  className?: string;
  focusable?: boolean;
}

export const ProgressBar = forwardRef<HTMLSpanElement, ProgressBarProps>(function ProgressBar(
  { label, progress, className, focusable = false },
  ref,
) {
  const percent = toPercent(progress);
  return (
    <span
      ref={ref}
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={percent}
      tabIndex={focusable ? -1 : undefined}
      className={cn("block rounded-full overflow-hidden", className)}
    >
      {/* Moved by transform, not width. */}
      <span
        className="block h-full w-full origin-left rounded-full bg-action transition-transform duration-200 motion-reduce:transition-none"
        style={{ transform: `scaleX(${percent / 100})` }}
      />
    </span>
  );
});
