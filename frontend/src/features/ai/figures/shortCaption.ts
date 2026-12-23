import { NUMBER } from "./placeFigures";

/** "Figure 1.", "Fig. 2(b):", "FIG. C1": a label, not the caption's first sentence. */
const LABEL = new RegExp(String.raw`^\W*(?:supplement\w* |extended data )?(?:fig(?:ure|\.)?|table)\s*${NUMBER}(?:\.?[a-z]\b)?(?:\([a-z]\))?\s*[.:|]?\s*`, "i");
const SENTENCE_END = /[.!?]["'”’)\]]*\s+(?=["'“‘([]*\p{Lu}|\([a-z]\)\s)/gu;
/** A full stop that ends a shortened word or an initial, not a sentence. */
const SHORTENED = /(?:^|[\s(])(?:et al|e\.g|i\.e|cf|vs|approx|ca|figs?|eqs?|refs?|secs?|tabs?|nos?|dr|mrs?|ms|prof|st|\p{Lu}(?:\.\p{Lu})*)\.$/iu;

/** A figure's label and the first sentence after it, for display only (IR-1451). */
export function shortCaption(caption: string): string {
  const text = caption.trim();
  const start = LABEL.exec(text)?.[0].length ?? 0;
  for (const end of text.matchAll(SENTENCE_END)) {
    if (end.index < start) continue;
    if (!SHORTENED.test(text.slice(start, end.index + 1))) return text.slice(0, end.index + end[0].length).trim();
  }
  return text;
}
