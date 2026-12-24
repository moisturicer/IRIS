/**
 * Page-action pills (IR-356): 44px, one filled primary per action row. `Button` has since become the same
 * pill (IR-1088: `size="page"`, `ButtonLink`); screens not yet moved still use these.
 */
import { SELECTED_RING } from "./highlightRoles";

const PILL =
  "inline-flex items-center justify-center gap-2 min-h-11 px-5 rounded-full text-sm font-semibold " +
  "transition-colors duration-200 disabled:opacity-60 disabled:cursor-not-allowed";

export const PILL_PRIMARY = `${PILL} bg-action text-action-ink shadow-card hover:bg-action-hover active:bg-action-press`;

/**
 * A small row action (IR-1325): a 28px pill inside a 44px (touch) / 36px target. `SMALL_ACTION_TARGET`
 * goes on the button, `SMALL_ACTION_PILL` on a span inside it.
 */
export const SMALL_ACTION_TARGET =
  "group inline-flex items-center min-h-11 reading-split:min-h-9 rounded-full disabled:cursor-not-allowed disabled:opacity-60";
export const SMALL_ACTION_PILL =
  "inline-flex h-7 items-center gap-1.5 rounded-full px-2.5 text-xs font-semibold text-ink ring-1 ring-divider " +
  "transition-colors duration-200 group-hover:bg-disabled-surface group-hover:text-ink";

export const PILL_SECONDARY = `${PILL} bg-transparent text-ink ring-1 ring-divider hover:bg-disabled-surface hover:text-ink`;

export const PILL_SELECTED = `${PILL} ${SELECTED_RING}`;
