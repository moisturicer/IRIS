import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** Each part of a UniLink page opens the same way: an icon, its name, and a count or a line. */
export function SectionHead({ id, icon, title, count, tone = "quiet", level = 2, children }: {
  id: string;
  icon: string;
  title: string;
  count?: number;
  /** `accent` for what is about other teams; `quiet` for everything else. */
  tone?: "accent" | "quiet";
  level?: 2 | 3;
  children?: ReactNode;
}) {
  const Heading = level === 2 ? "h2" : "h3";
  return (
    <div className="flex items-start gap-3">
      <span aria-hidden className={cn("mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-control",
        tone === "accent" ? "bg-accent/10 text-accent" : "bg-surface text-ink-quiet ring-1 ring-divider")}>
        <i className={`fas ${icon} text-small`} />
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-baseline gap-x-2">
          <Heading id={id} className={cn("font-display font-semibold text-ink", level === 2 ? "text-title" : "text-heading")}>{title}</Heading>
          {count !== undefined && <span className="rounded-full bg-surface px-2 text-small font-semibold tabular-nums text-ink-quiet ring-1 ring-divider">{count}</span>}
        </div>
        {children && <p className="mt-0.5 text-small text-ink-quiet">{children}</p>}
      </div>
    </div>
  );
}
