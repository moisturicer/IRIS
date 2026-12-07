import { IrisLoader } from "@/components/brand/IrisBrand";

import { SlowLoadNotice, useLoadStage } from "./slowLoad";

interface SpinnerProps {
  size?: "sm" | "md" | "lg";
  className?: string;
  /** Says what is loading and makes the loader a polite status (`md`/`lg`). */
  label?: string;
  /**
   * Reads again. Given, a `md`/`lg` loader offers Try again once it has gone on
   * for 10 s (IR-1078); a line saying it is still working appears after 2 s either way.
   */
  onRetry?: () => void;
}

const SIZE: Record<string, string> = {
  sm: "h-4 w-4",
  md: "h-7 w-7",
  lg: "h-10 w-10",
};

/**
 * A page or panel loading uses the Folio Ribbon loader (IR-744); `sm` stays a
 * plain ring because it sits inside a button beside words like "Deleting…".
 *
 * Pass `label` where nothing else announces the wait; leave it out where the
 * caller already has its own `role="status"` text (ProtectedRoute,
 * the Publish dialog) or the ring sits beside a verb.
 */
export function Spinner({ size = "md", className = "", label, onRetry }: SpinnerProps) {
  // Called before the early return: a hook cannot depend on `size`.
  const { stage, restart } = useLoadStage();
  if (size !== "sm") {
    return (
      <div aria-live="polite" className="flex flex-col items-center gap-3">
        <IrisLoader className={`${SIZE[size]} text-attention ${className}`} label={label} />
        <SlowLoadNotice stage={stage} onRetry={onRetry} onRestart={restart} />
      </div>
    );
  }
  return (
    <svg
      className={`animate-spin motion-reduce:animate-none ${SIZE.sm} text-attention ${className}`}
      fill="none"
      viewBox="0 0 24 24"
      aria-hidden
      focusable={false}
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
    </svg>
  );
}
