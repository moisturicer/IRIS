/**
 * The scan behind `fontSize.test.ts` (IR-1037): type roles are the only way to size text. Both files are
 * excluded from the scan, since their examples are what it rejects.
 */

export interface ArbitrarySize {
  /** The class as written, without any variant prefix: `text-[13px]`. */
  cls: string;
  /** The size in px; a `rem` size is multiplied by 16. */
  px: number;
}

/** The floor the spec sets for any text (frontend_redesign_spec section 4.12). */
export const MIN_TEXT_PX = 12;

// Only a word or hyphen is ruled out before `text-`, so `md:` and `!` still match.
const ARBITRARY_SIZE = /(?<![\w-])text-\[(\d+(?:\.\d+)?)(px|rem)\]/g;

export function arbitraryFontSizes(source: string): ArbitrarySize[] {
  return Array.from(source.matchAll(ARBITRARY_SIZE), ([cls, value, unit]) => ({
    cls,
    px: unit === "rem" ? Number(value) * 16 : Number(value),
  }));
}

export function isBelowFloor(size: ArbitrarySize): boolean {
  return size.px < MIN_TEXT_PX;
}

/**
 * The type role nearest a pixel size, for the failure message. 14 px has no
 * role of its own: IR-1038 settles it as `text-body`.
 */
export function suggestedRole(px: number): string {
  if (px < MIN_TEXT_PX) return "text-label (12 px, the floor)";
  if (px <= 12) return "text-label";
  if (px <= 13) return "text-small";
  if (px <= 15) return "text-body";
  if (px <= 17) return "text-heading";
  if (px <= 24) return "text-title";
  return "text-display";
}
