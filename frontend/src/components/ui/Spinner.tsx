import { IrisLoader } from "@/components/brand/IrisBrand";

import { SlowLoadNotice, useLoadStage } from "./slowLoad";

interface SpinnerProps {
  size?: "sm" | "md" | "lg";
  className?: string;
  label?: string;
  /** Given, a `md`/`lg` loader offers Try again after 10 s (IR-1078). */
  onRetry?: () => void;
}

const SIZE: Record<string, string> = {
  sm: "h-4 w-4",
  md: "h-7 w-7",
  lg: "h-10 w-10",
};

/**
 * `md`/`lg` use the Folio Ribbon loader (IR-744); `sm` is a plain ring inside a button. Leave `label` out
 * where the caller already has `role="status"` text or a verb beside it.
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
