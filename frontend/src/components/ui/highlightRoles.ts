/**
 * One look per kind of highlight (IR-1097; DESIGN.md "Decided changes"). A screen asks for the role and
 * never picks a tint by hand. Yellow is for search matches only and rose for a reviewer's marks only; a
 * warning or error is white with a Rule Stone outline, maroon text, an icon and a word. Status tones are in
 * `statusTones.ts`. `test/palette.test.ts` keeps the retired tints (`brand-50/100/200`) out of the source.
 */

/** Where you are: the current page, tab, conversation or a comment you jumped to. No coloured stripe. */
export const HERE = "bg-selected font-semibold text-ink";

/** Current navigation item in the shell, which follows the selected theme. */
export const SHELL_HERE = "bg-selected font-semibold text-ink";

/**
 * An option you chose, such as a filter or option card. Outlined, never maroon, so it reads apart from the
 * filled `HERE`.
 */
export const SELECTED = "border-ink bg-surface text-ink ring-1 ring-ink";

/** `SELECTED` for a control drawn with a ring and no border (a pill, a chip). */
export const SELECTED_RING = "bg-surface text-ink ring-2 ring-ink";

/**
 * A segment of a segmented control that is chosen: white and raised on the
 * stone track, with a Rule Stone hairline. The unchosen segments sit flat.
 */
export const SELECTED_SEGMENT = "bg-surface text-ink shadow-card ring-1 ring-divider";

/**
 * IRIS pointing at a source: a page citation or a source number. Maroon text on
 * white with a Rule Stone hairline, and a maroon fill on hover.
 */
export const REFERENCE =
  "bg-surface text-attention ring-1 ring-divider transition-colors duration-150 " +
  "hover:bg-action hover:text-action-ink hover:ring-focus motion-reduce:transition-none";

/** A word a search matched: the one yellow, with Ink on it (14:1). */
export const MATCH = "bg-hl text-ink";
