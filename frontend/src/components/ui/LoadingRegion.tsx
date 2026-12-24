import type { ReactNode } from "react";

import { SlowLoadNotice, useLoadStage, usePlaceholderDelay } from "./slowLoad";

interface LoadingRegionProps {
  label: string;
  /** Given, Try again is offered once the wait passes 10 s (IR-1078). */
  onRetry?: () => void;
  className?: string;
  children: ReactNode;
}

/**
 * A loading placeholder of a screen's own shape, with what `Skeleton` gives the generic one. Shapes, and
 * their room, appear only after 400 ms (IR-1314); the label is in the region from the first frame.
 */
export function LoadingRegion({ label, onRetry, className, children }: LoadingRegionProps) {
  const { stage, restart } = useLoadStage();
  const showShapes = usePlaceholderDelay();
  return (
    <div role="status">
      <span className="sr-only">{label}</span>
      {showShapes ? <div aria-hidden className={className}>{children}</div> : <div aria-hidden />}
      <SlowLoadNotice stage={stage} onRetry={onRetry} onRestart={restart} className="mt-4" />
    </div>
  );
}
