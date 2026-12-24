/**
 * Off palette (IR-358; 01-design-system.md §0): any colour utility outside `stone` and `brand`, plus
 * `brand-400` to `brand-600`, which are bright reds. `gray`/`slate` and see-through white backgrounds are
 * checked separately, each with a shrinking allowlist (IR-558): `stone` is the one grey, and content is the
 * opaque `surface` or `overlay`.
 */
const UTILITIES = [
  "bg", "text", "border", "border-[xytblrse]", "ring", "ring-offset", "outline",
  "divide", "fill", "stroke", "from", "via", "to", "placeholder", "decoration",
  "accent", "caret", "shadow",
].join("|");

const HUES = [
  "green", "emerald", "amber", "orange", "yellow", "red", "rose", "blue", "sky",
  "indigo", "violet", "purple", "teal", "cyan", "lime", "pink", "fuchsia",
].join("|");

const SHADE = "(?:50|[1-9]00|950)";

const OFF_PALETTE = new RegExp(
  `(?<![\\w-])(?:${UTILITIES})-(?:(?:${HUES})-${SHADE}|brand-[4-6]00)(?![\\w-])`,
  "g",
);

export function offPaletteClasses(source: string): string[] {
  return [...new Set(source.match(OFF_PALETTE) ?? [])];
}

const GREYS = ["gray", "slate"].join("|");

const OFF_GREY = new RegExp(
  `(?<![\\w-])(?:${UTILITIES})-(?:${GREYS})-${SHADE}(?![\\w-])`,
  "g",
);

export function offGreyClasses(source: string): string[] {
  return [...new Set(source.match(OFF_GREY) ?? [])];
}

/**
 * The retired highlight tints (IR-1097, D6; DESIGN.md "Decided changes"): pale pinks, gold and cream. Each
 * kind of highlight now has its own look (`components/ui/highlightRoles.ts`).
 */
const RETIRED = [
  "brand-(?:50|100|200)",
  "brand/(?:5|10)",
  "gold(?:-(?:light|dark))?",
  "cream",
].join("|");

const RETIRED_TINT = new RegExp(
  `(?<![\\w-])(?:${UTILITIES})-(?:${RETIRED})(?![\\w-])`,
  "g",
);

export function retiredTintClasses(source: string): string[] {
  return [...new Set(source.match(RETIRED_TINT) ?? [])];
}

// The hexes the audit found loose in components, and the wash itself.
const STRAY_HEX = /#(?:fbe4e4|fcfcfb|5a0c0f|fdf2f2)(?![0-9a-f])/gi;

export function strayHexes(source: string): string[] {
  return [...new Set((source.match(STRAY_HEX) ?? []).map((h) => h.toLowerCase()))];
}

// White at any opacity below 100, in the `/60` or `/[0.6]` form; `/100` is opaque and passes.
const SEE_THROUGH_WHITE = /(?<![\w-])bg-white\/(?!100(?![\w-]))(?:\d{1,3}|\[[^\]]+\])(?![\w-])/g;

export function seeThroughWhiteClasses(source: string): string[] {
  return [...new Set(source.match(SEE_THROUGH_WHITE) ?? [])];
}
