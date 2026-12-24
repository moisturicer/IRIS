/**
 * How many arbitrary font sizes each file may still hold (IR-1037). It only shrinks; adding a file or
 * raising a number needs a reason in the PR.
 */

/** Sizes of 12 px or more, by file. */
export const FONT_SIZE_ALLOWANCE: Record<string, number> = {
};

/** Under the 12 px floor; when empty the floor holds everywhere. */
export const SUB_12PX_ALLOWANCE: Record<string, number> = {
};
