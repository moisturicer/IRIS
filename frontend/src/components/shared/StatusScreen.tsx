import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

interface StatusScreenProps {
  /** A Font Awesome icon class, e.g. `fa-compass`. Decorative only. */
  icon:      string;
  title:     string;
  message?:  ReactNode;
  /** For someone reporting the problem (`Error 404`). Never the headline (IR-745). */
  code?:     string;
  /** The way out: links or buttons the caller renders, primary first. */
  actions?:  ReactNode;
  /** Anything below the actions, such as a details disclosure. */
  children?: ReactNode;
  /** For a failure, not an absence; announced as an alert. */
  tone?:     "neutral" | "error";
  /**
   * Fill the window, for a screen drawn with no app shell around it -- the
   * last-resort fallback when the shell itself failed.
   */
  standalone?: boolean;
}

/**
 * A whole page standing in for the one asked for (IR-745): Not found, Access denied, Something went
 * wrong. It owns the page's `h1`; `EmptyState` is the section-sized sibling.
 */
export function StatusScreen({
  icon,
  title,
  message,
  code,
  actions,
  children,
  tone = "neutral",
  standalone = false,
}: StatusScreenProps) {
  const error = tone === "error";

  return (
    <div
      className={cn(
        "flex items-center justify-center px-4 py-16",
        standalone ? "min-h-screen bg-canvas" : "min-h-[60vh]",
      )}
    >
      <div role={error ? "alert" : undefined} className="w-full max-w-md text-center">
        <div
          className={cn(
            "mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-card text-xl",
            error ? "bg-disabled-surface text-attention" : "bg-disabled-surface text-ink-quiet",
          )}
        >
          <i className={cn("fas", icon)} aria-hidden="true" />
        </div>
        <h1 className="font-display text-title font-semibold text-ink">{title}</h1>
        {message && <div className="mt-2 text-body text-ink-quiet">{message}</div>}
        {code && <p className="mt-3 text-label font-medium text-ink-quiet">{code}</p>}
        {actions && (
          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">{actions}</div>
        )}
        {children && <div className="mt-6 text-left">{children}</div>}
      </div>
    </div>
  );
}
