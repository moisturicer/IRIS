import { AskIrisGlyph } from "@/components/brand/IrisBrand";
import { cn } from "@/lib/utils";

/** Ask IRIS icons. The Folio Ribbon mark (IR-744) draws in `currentColor`, so it stays legible on maroon and dark surfaces. */

interface IconProps {
  className?: string;
  /** Give the icon an accessible name; omit it when adjacent text already names the thing. */
  title?: string;
}

function a11y(title?: string) {
  return title
    ? { role: "img" as const, "aria-label": title }
    : { "aria-hidden": true as const, focusable: false as const };
}

export function AskIrisEmblem({ className = "w-6 h-6", title }: IconProps) {
  return <AskIrisGlyph className={cn("text-accent", className)} title={title} />;
}

export function AskIrisMark({ className = "w-5 h-5", title }: IconProps) {
  return <AskIrisGlyph className={className} title={title} />;
}

/** Sets the I of its bubble in type while an answer is written; fades instead under reduced motion. */
export function SynthesisIcon({
  className = "w-4 h-4",
  title,
  spinning = false,
}: IconProps & { spinning?: boolean }) {
  return <AskIrisGlyph className={className} title={title} answering={spinning} />;
}

/** The toggle for the conversations pane (IR-1233). Decorative: the button holding it carries the name. */
export function PanelLeftIcon({ className = "size-5" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      {...a11y()}
    >
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M9 3v18" />
    </svg>
  );
}
