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

export function GroundedCitationIcon({ className = "w-4 h-4", title }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      {...a11y(title)}
    >
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" fill="currentColor" fillOpacity="0.07" />
      <polyline points="14 2 14 8 20 8" />
      {/* Emerald check is the one hue that must not inherit — "verified" reads
          as green regardless of the surrounding text colour. */}
      <path d="M8.75 13.25l2.25 2.25 4.25-4.25" stroke="#6B0F12" strokeWidth="2.2" />
    </svg>
  );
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
