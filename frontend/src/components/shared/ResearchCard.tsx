/**
 * One card for a research record (IR-405; spec §4.12).
 *
 * It replaces four renderings of a record as each screen adopts it: Discover's
 * card (F2), My Library's rows and My Workspace's case card (F4), and the
 * review queue's rows (IR-268). It is presentation only. Every slot is filled
 * by the caller, so the card never fetches, never decides what a viewer may
 * do, and never words a status: that wording comes from the server.
 *
 * The title is the card's one link, or its one button (`onOpen`). It is stretched over the whole card, so
 * the card is a single large target without an `onClick` on the article.
 * Only `status` and `actions` sit above that link, so **only they may hold
 * controls**. Everything else is text: a link put in the byline or summary
 * would sit under the stretched link and could not be clicked.
 */
import { useId, type ReactNode } from "react";
import { Link } from "react-router-dom";

import { COLOUR_TRANSITION, STRETCHED_FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";

interface ResearchCardProps {
  /** Where the title leads: the record's Paper View. */
  href?:     string;
  /** For a record with no page this reader may open: the title is a button that calls it, in place of `href`. */
  onOpen?:   () => void;
  title:     string;
  /** The title as shown, when it carries markup such as search highlights; `title` stays its name. */
  titleContent?: ReactNode;
  /** `list` is a full-width row for feeds; `grid` a compact tile. */
  layout?:   "list" | "grid";
  /** The line above the title: category and record type. */
  eyebrow?:  ReactNode;
  /** Set at the end of the eyebrow line, e.g. the year. */
  meta?:     ReactNode;
  /** Authors. */
  byline?:   ReactNode;
  /** Why this card is in the list, before the summary. Text only. */
  reason?:   ReactNode;
  /** The abstract or a summary, clamped. */
  summary?:  ReactNode;
  /** Replaces the default clamp (4 lines in a tile, 3 in a row), since `cn` does not merge two clamps. */
  summaryClassName?: string;
  /**
   * A small picture beside a full-width row (Discover's 96 px page outline, IR-1082).
   * The facts and actions then sit under the text, not in a strip across the
   * picture, so the row is as short as its text. It is under the title's link.
   */
  thumbnail?: ReactNode;
  /** The status line: typically a `StatusBadge` and where the record is. */
  status?:   ReactNode;
  /** What happens next, for whoever is looking. Prefixed "Next step:". */
  nextStep?: ReactNode;
  /** Passive facts in the footer: views, files, dates. */
  footer?:   ReactNode;
  /** Optional tone for the footer on a particular surface. */
  footerClassName?: string;
  /** Buttons and menus in the footer: Save, Cite, Continue. */
  actions?:  ReactNode;
  /** The title's heading level; 2 under a page's `h1`, 3 inside a section. */
  headingLevel?: 2 | 3;
  /**
   * A working list rather than a feed (My Library, IR-410): the title stays at
   * `text-title` at every width and the padding stays compact, so a screen
   * holds several records instead of two.
   */
  compact?: boolean;
}

export function ResearchCard({
  href,
  onOpen,
  title,
  titleContent,
  layout = "list",
  eyebrow,
  meta,
  byline,
  reason,
  summary,
  summaryClassName,
  thumbnail,
  status,
  nextStep,
  footer,
  footerClassName,
  actions,
  headingLevel = 2,
  compact = false,
}: ResearchCardProps) {
  const titleId = useId();
  const Heading = headingLevel === 2 ? "h2" : "h3";
  const grid = layout === "grid";
  const titleClass = cn(
    "rounded-control hover:text-attention",
    COLOUR_TRANSITION,
    STRETCHED_FOCUS_RING,
    "after:absolute after:inset-0 after:rounded-card after:content-['']",
  );
  const hasFooter = Boolean(footer || actions);
  const footerContent = <>
    {footer && <div className="flex flex-wrap items-center gap-4 text-small text-ink-quiet">{footer}</div>}
    {actions && <div className="relative z-10 ml-auto flex items-center gap-1.5">{actions}</div>}
  </>;

  const content = <>
    {(eyebrow || meta) && (
      <div className="flex items-start justify-between gap-3 mb-1.5 text-label font-medium text-ink-quiet">
        {eyebrow && <span className="min-w-0">{eyebrow}</span>}
        {meta && <span className="shrink-0 whitespace-nowrap ml-auto">{meta}</span>}
      </div>
    )}

    <Heading
      id={titleId}
      className={cn(
        "font-display font-semibold text-ink",
        grid ? "text-title break-words" : compact ? "text-title" : "text-title md:text-display",
      )}
    >
      {href ? (
        <Link to={href} className={titleClass}>{titleContent ?? title}</Link>
      ) : (
        <button type="button" aria-haspopup="dialog" onClick={onOpen} className={cn(titleClass, "max-w-full break-words text-left")}>
          {titleContent ?? title}
        </button>
      )}
    </Heading>

    {byline && <p className="mt-1 break-words text-small font-medium text-attention">{byline}</p>}

    {reason && <div className="mt-2">{reason}</div>}

    {summary && (
      <p className={cn(thumbnail ? "mt-1" : "mt-2", "text-body text-ink-quiet", summaryClassName ?? (grid ? "line-clamp-4" : "line-clamp-3"))}>
        {summary}
      </p>
    )}

    {(status || nextStep) && (
      <div className={cn("flex flex-wrap items-center gap-x-3 gap-y-1.5 text-small", grid ? "mt-auto pt-4" : "mt-3")}>
        {status && <span className="relative z-10 inline-flex flex-wrap items-center gap-2">{status}</span>}
        {nextStep && (
          <p className="inline-flex items-start gap-1.5 text-ink">
            <i className="fas fa-arrow-right mt-1 text-ink-quiet" aria-hidden="true" />
            <span>
              <span className="font-semibold">Next step:</span> {nextStep}
            </span>
          </p>
        )}
      </div>
    )}
  </>;

  return (
    <article
      aria-labelledby={titleId}
      className={cn(
        "group relative flex flex-col bg-surface rounded-card border border-divider",
        COLOUR_TRANSITION,
        "hover:border-divider hover:shadow-card-md",
        "focus-within:border-divider",
        grid && "h-full",
      )}
    >
      <div className={cn("flex-1", thumbnail ? "flex items-start gap-4 px-card-compact py-3" : cn("p-card-compact", !compact && "md:p-card"), grid && "flex flex-col")}>
        {thumbnail ? <>
          <div className="min-w-0 flex-1">
            {content}
            {hasFooter && <div className="mt-2 flex flex-wrap items-center justify-between gap-3">{footerContent}</div>}
          </div>
          {thumbnail}
        </> : content}
      </div>

      {hasFooter && !thumbnail && (
        <div className={cn("flex flex-wrap items-center justify-between gap-3 border-t border-divider px-card-compact py-3", !compact && "md:px-card", footerClassName)}>
          {footerContent}
        </div>
      )}
    </article>
  );
}
