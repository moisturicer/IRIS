import type { Region } from "@/types/ai";

/**
 * Citation rectangles over a rendered page (IR-334, IR-335), positioned in percentages so they scale with
 * the page at any zoom. Empty `regions` draws nothing: extraction recovered no rectangle.
 */
/**
 * How the landing is drawn: a citation is outlined in maroon and flashes; the
 * reader's own highlight only flashes into its wash, with no outline (IR-581).
 */
export type LandingLook = "citation" | "highlight";

export function CitationOverlay({ regions, look = "citation" }: { regions: Region[]; look?: LandingLook }) {
  if (regions.length === 0) return null;

  return (
    <div className="absolute inset-0 pointer-events-none" aria-hidden="true">
      {regions.map((region, index) => (
        <div
          key={index}
          className={look === "highlight"
            ? "absolute rounded-none motion-safe:animate-citation-flash"
            : "absolute rounded-none ring-2 ring-focus motion-safe:animate-citation-flash"}
          style={{
            left:   `${region.left * 100}%`,
            top:    `${region.top * 100}%`,
            width:  `${(region.right - region.left) * 100}%`,
            height: `${(region.bottom - region.top) * 100}%`,
          }}
        />
      ))}
    </div>
  );
}
