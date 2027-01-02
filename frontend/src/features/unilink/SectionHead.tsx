import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** The maroon panel that results and your proposals sit on, as white cards. */
export const PANEL = "rounded-card bg-binding p-4 text-action-ink sm:p-5";

/** Each part of a UniLink page opens the same way: an icon, its name, and a count or a line. */
export function SectionHead({ id, icon, title, count, tone = "quiet", level = 2, children }: {
  id: string;
  icon: string;
  title: string;
  count?: number;
  /** `panel` on a maroon panel. */
  tone?: "accent" | "quiet" | "panel";
  level?: 2 | 3;
  children?: ReactNode;
}) {
  const Heading = level === 2 ? "h2" : "h3";
  const panel = tone === "panel";
  return (
    <div className="flex items-start gap-3">
      <span aria-hidden className={cn("mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-control",
        panel ? "bg-action-ink/15 text-action-ink" : tone === "accent" ? "bg-accent/10 text-accent" : "bg-surface text-ink-quiet ring-1 ring-divider")}>
        <i className={`fas ${icon} text-small`} />
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-baseline gap-x-2">
          <Heading id={id} className={cn("font-display font-semibold", panel ? "text-action-ink" : "text-ink", level === 2 ? "text-title" : "text-heading")}>{title}</Heading>
          {count !== undefined && <span className="rounded-full bg-surface px-2 text-small font-semibold tabular-nums text-ink-quiet ring-1 ring-divider">{count}</span>}
        </div>
        {children && <p className={cn("mt-0.5 text-small", panel ? "text-action-ink/85" : "text-ink-quiet")}>{children}</p>}
      </div>
    </div>
  );
}
