/**
 * A longer run with no space is broken (IR-930): `remark-gfm`'s email autolink is quadratic in it.
 * A break can dangle a URL, drop a citation chip or cut a code line; `remarkLimitMath` takes it back out of formulas.
 */
export const MAX_RUN_CHARS = 512;

/** A zero-width space: invisible, offers the browser a place to wrap, and is
 *  not part of any email or URL, so the autolink scan stops at it. */
export const BREAK = String.fromCharCode(0x200b);

// A run is non-space, non-break text, so a run already cut by an earlier pass
// (or by a model that wrote its own break) is measured from its break.
const LONG_RUN = new RegExp(`[^\\s${BREAK}]{${MAX_RUN_CHARS + 1},}`, "gu");
const PIECE = new RegExp(`.{1,${MAX_RUN_CHARS}}`, "gsu");

/** `text` with a {@link BREAK} inside every run longer than {@link MAX_RUN_CHARS}. */
export function breakLongRuns(text: string): string {
  return text.replace(LONG_RUN, (run) => (run.match(PIECE) ?? [run]).join(BREAK));
}
