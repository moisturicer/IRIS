import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

interface EmptyStateProps {
  /** A Font Awesome icon class, e.g. `fa-inbox`. Decorative only. */
  icon?:    string;
  title:    string;
  message?: ReactNode;
  /** The next step, when there is one: a button or link the caller renders. */
  action?:  ReactNode;
  /** For a load that failed, not an empty result; announced as an alert. */
  tone?:    "neutral" | "error";
  /** Draw it as a card of its own, for a feed with no other frame around it. */
  framed?:  boolean;
}

/**
 * What a list, feed or section shows when it has nothing (IR-405). The title is a heading, so heading
 * navigation reaches it.
 */
export function EmptyState({
  icon = "fa-inbox",
  title,
  message,
  action,
  tone = "neutral",
  framed = false,
}: EmptyStateProps) {
  const error = tone === "error";

  return (
    <div
      role={error ? "alert" : undefined}
      className={cn(
        "flex flex-col items-center justify-center text-center px-6 py-16",
        framed && "bg-surface rounded-card border border-divider",
      )}
    >
      <div
        className={cn(
          "w-12 h-12 rounded-card flex items-center justify-center mb-3 text-lg",
          error ? "bg-disabled-surface text-attention" : "bg-disabled-surface text-ink-quiet",
        )}
      >
        <i className={cn("fas", icon)} aria-hidden="true" />
      </div>
      <h2 className="text-heading font-semibold text-ink">{title}</h2>
      {message && <p className="text-small text-ink-quiet mt-1">{message}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
