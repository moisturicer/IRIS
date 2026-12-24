/** Class strings shared by hand-built form controls (IR-360), so they read like `Input`. */

export function fieldClasses(invalid: boolean): string {
  return `w-full border rounded-control px-3 py-2 text-control text-ink outline-none transition-colors
    placeholder:text-ink-quiet disabled:bg-disabled-surface disabled:text-ink-quiet
    ${invalid
      // Maroon is also the focus colour, so an invalid field takes a heavier ring on focus.
      ? "border-attention focus:border-attention focus:ring-2 focus:ring-focus"
      : "border-field focus:border-attention focus:ring-1 focus:ring-focus"}`;
}

export const LABEL = "block text-body font-medium text-ink mb-1";

/** `accent-accent` colours the tick: without @tailwindcss/forms it stays the browser's blue. */
export const CHECKBOX = "w-4 h-4 rounded-control border-field text-attention accent-accent focus:ring-focus";

export const WARNING_NOTICE =
  "flex items-start gap-2 rounded-control border border-divider bg-surface px-4 py-3 text-body text-attention";

export const LOAD_ERROR = WARNING_NOTICE;
