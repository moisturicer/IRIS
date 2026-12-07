/**
 * Class strings hand-built form controls share (IR-360), so a select
 * or textarea reads the same as `Input` beside it.
 */

/** A text control's box: the semantic field edge at rest and attention when invalid. */
export function fieldClasses(invalid: boolean): string {
  return `w-full border rounded-control px-3 py-2 text-control text-ink outline-none transition-colors
    placeholder:text-ink-quiet disabled:bg-disabled-surface disabled:text-disabled-ink
    ${invalid
      // Maroon is also the focus colour, so an invalid field keeps its maroon
      // border and takes a heavier ring on focus (IR-359's Input).
      ? "border-attention focus:border-attention focus:ring-2 focus:ring-focus"
      : "border-field focus:border-attention focus:ring-1 focus:ring-focus"}`;
}

/** A field's label. */
export const LABEL = "block text-body font-medium text-ink mb-1";

/**
 * A checkbox in the palette. `accent-brand` colours the tick: with no
 * @tailwindcss/forms, `text-attention` alone leaves a checked box the browser's blue.
 */
export const CHECKBOX = "w-4 h-4 rounded-control border-field text-attention accent-brand focus:ring-focus";

/** A warning notice: maroon, with a glyph supplied by the caller. */
export const WARNING_NOTICE =
  "flex items-start gap-2 rounded-control border border-divider bg-surface px-4 py-3 text-body text-attention";

/** Load failures use the same attention tone as warnings. */
export const LOAD_ERROR = WARNING_NOTICE;
