import { useId } from "react";

import { cn } from "@/lib/utils";
import {
  ASK,
  ASK_VIEWBOX,
  MARK,
  MARK_VIEWBOX,
  SEARCH,
  SEARCH_VIEWBOX,
  WORDMARK,
  WORDMARK_VIEWBOX,
} from "./brandPaths";

/**
 * The Folio Ribbon identity (IR-744), traced from docs/brand/folio-ribbon/final. Everything fills with
 * `currentColor`; reversed versions are only ever white on Binding Maroon.
 *
 * Give a mark a `title` when it is the only thing naming IRIS; otherwise the SVG is hidden from
 * assistive tech.
 */

interface GlyphProps {
  className?: string;
  title?: string;
}

function a11y(title?: string) {
  return title
    ? { role: "img" as const, "aria-label": title }
    : { "aria-hidden": true as const, focusable: false as const };
}

function MarkPaths() {
  return (
    <>
      <path className="iris-leaf-tl" d={MARK.leafTopLeft} />
      <path className="iris-leaf-br" d={MARK.leafBottomRight} />
      <path className="iris-ribbon-tr" d={MARK.ribbonTopRight} />
      <path className="iris-ribbon-bl" d={MARK.ribbonBottomLeft} />
    </>
  );
}

/** The mark alone: two leaves and two ribbons, with the I in the space they leave. */
export function IrisMark({ className = "h-8 w-8", title }: GlyphProps) {
  return (
    <svg viewBox={MARK_VIEWBOX} className={className} fill="currentColor" fillRule="evenodd" {...a11y(title)}>
      <MarkPaths />
    </svg>
  );
}

export function IrisWordmark({ className = "h-4", title }: GlyphProps) {
  return (
    <svg viewBox={WORDMARK_VIEWBOX} className={className} fill="currentColor" fillRule="evenodd" {...a11y(title)}>
      <path d={WORDMARK} />
    </svg>
  );
}

/**
 * The loader, a 2 s loop (see `.iris-loading` in index.css, a slow fade under reduced motion). With a
 * `label` it is a polite status; without one it is decorative.
 */
export function IrisLoader({ className = "h-8 w-8 text-accent", label }: { className?: string; label?: string }) {
  const svg = (
    <svg
      viewBox={MARK_VIEWBOX}
      className={cn("iris-loading", className)}
      fill="currentColor"
      fillRule="evenodd"
      aria-hidden
      focusable={false}
    >
      <MarkPaths />
    </svg>
  );
  if (!label) return svg;
  return (
    <span role="status" aria-label={label} className="inline-flex">
      {svg}
    </span>
  );
}

/** Search: a lens cut like the folio's ribbons, and its handle. One colour. */
export function SearchGlyph({ className = "h-4 w-4", title }: GlyphProps) {
  return (
    <svg viewBox={SEARCH_VIEWBOX} className={className} fill="currentColor" fillRule="evenodd" {...a11y(title)}>
      <path d={SEARCH.lens} />
      <path d={SEARCH.handle} />
    </svg>
  );
}

/**
 * Ask IRIS's bubble. At rest it is one path; `answering` animates the I through a mask, because a hole in
 * a single path cannot be animated.
 */
export function AskIrisGlyph({ className = "h-5 w-5", title, answering = false }: GlyphProps & { answering?: boolean }) {
  const maskId = `iris-ask-mask-${useId().replace(/:/g, "")}`;
  return (
    <svg
      viewBox={ASK_VIEWBOX}
      className={cn(answering && "iris-answering", className)}
      fill="currentColor"
      fillRule="evenodd"
      {...a11y(title)}
    >
      {answering ? (
        <>
          <mask id={maskId} maskUnits="userSpaceOnUse" x="0" y="0" width="24" height="24">
            <rect width="24" height="24" fill="#fff" />
            <g fill="#000">
              {ASK.letterParts.map(([x, y, width, height], part) => (
                <rect key={part} className={`iris-ask-part iris-ask-part-${part + 1}`} x={x} y={y} width={width} height={height} />
              ))}
            </g>
          </mask>
          <path d={ASK.bubble} mask={`url(#${maskId})`} />
        </>
      ) : (
        <path d={`${ASK.bubble} ${ASK.letter}`} />
      )}
    </svg>
  );
}
