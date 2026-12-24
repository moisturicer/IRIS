import { useEffect, useState, type CSSProperties } from "react";

import { SlowLoadNotice, useLoadStage, usePlaceholderDelay } from "./slowLoad";

/** The one loading placeholder (IR-158). The bars are `aria-hidden`; `label` is what gets announced. */

/**
 * One pulsing placeholder shape (IR-1043); every loading screen is built from these, never its own
 * `animate-pulse` box. `tone="soft"` is a body line or card content, `"strong"` a heading. The caller hides
 * it (`LoadingRegion` does).
 */
const SHAPE = { control: "rounded-control", card: "rounded-card", pill: "rounded-full" } as const;

export function SkeletonBlock({ tone = "soft", shape = "control", className = "", style }: {
  tone?: "soft" | "strong";
  /** The corner of what it stands in for: a control or line, a card, or a pill or avatar. */
  shape?: "control" | "card" | "pill";
  className?: string;
  style?: CSSProperties;
}) {
  return (
    <div
      className={`${SHAPE[shape]} animate-pulse motion-reduce:animate-none ${tone === "strong" ? "bg-selected" : "bg-disabled-surface"} ${className}`}
      style={style}
    />
  );
}

interface SkeletonProps {
  rows?: number;
  label?: string;
  className?: string;
  /** Given, Try again is offered after 10 s (IR-1078). */
  onRetry?: () => void;
}

export function Skeleton({ rows = 3, label = "Loading…", className = "", onRetry }: SkeletonProps) {
  // A region inserted already populated is generally not announced by NVDA or JAWS, so paint it empty and
  // fill it on the next tick.
  const [announce, setAnnounce] = useState(false);
  useEffect(() => setAnnounce(true), []);
  const { stage, restart } = useLoadStage();
  // The bars, and the padding and size around them, wait 400 ms (IR-1314), so a
  // fast or empty answer never flashes lines of text it won't have.
  const showShapes = usePlaceholderDelay();

  return (
    <div
      role="status"
      aria-live="polite"
      aria-busy="true"
      className={showShapes ? `p-8 ${className}` : undefined}
    >
      <span className="sr-only">{announce ? label : ""}</span>
      {showShapes ? (
        <div className="flex flex-col gap-3" aria-hidden="true">
          {Array.from({ length: rows }, (_, i) => (
            <SkeletonBlock
              key={i}
              tone="strong"
              className="h-4"
              // Ragged widths read as content.
              style={{ width: `${100 - i * 8}%` }}
            />
          ))}
        </div>
      ) : (
        <div aria-hidden="true" />
      )}
      <SlowLoadNotice stage={stage} onRetry={onRetry} onRestart={restart} className="mt-4" />
    </div>
  );
}
