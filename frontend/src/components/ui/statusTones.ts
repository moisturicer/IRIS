/**
 * The five status tones (IR-356, IR-1290). A tone is chosen by what a state means and is never the only
 * signal. No tone is filled: a solid maroon fill is the one action to take next.
 */
export const TONES = {
  quiet:     "bg-transparent text-ink ring-1 ring-divider",
  /** With a reviewer, or recoverable. */
  active:    "bg-surface text-review ring-1 ring-review-line",
  /** An office cleared it or kept its clearance. */
  cleared:   "bg-surface text-cleared ring-1 ring-cleared-line",
  /** Terminal or blocking: someone must act. */
  attention: "bg-surface text-attention ring-[1.5px] ring-focus",
  /** Finished. Never out-shouts a title (IR-1097). */
  settled:   "bg-surface text-ink ring-1 ring-ink",
} as const;

export type Tone = keyof typeof TONES;
