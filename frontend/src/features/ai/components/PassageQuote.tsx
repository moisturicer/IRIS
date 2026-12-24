import katex from "katex";
import "katex/dist/katex.min.css";
import { MAX_FORMULA_CHARS } from "./mathLimit";

/** A Passage's exact words (IR-284), and the notices shown under an answer. */

const DISPLAY_MATH = /\$\$([\s\S]+?)\$\$/g;

/**
 * KaTeX HTML for one formula, or `null` to show the source. `trust` stays off, so `\href`, `\url` and `\html*`
 * cannot make a link. `throwOnError: false` covers parse errors only, so over-long formulas are refused and overflows caught.
 */
function typeset(source: string): string | null {
  if (source.length > MAX_FORMULA_CHARS) return null;
  try {
    return katex.renderToString(source, { throwOnError: false, displayMode: true });
  } catch {
    return null;
  }
}

/** A passage's `$$...$$` formulas rendered; not run through Markdown. */
export function withMathRendered(text: string) {
  const parts: React.ReactNode[] = [];
  let last = 0;
  for (const match of text.matchAll(DISPLAY_MATH)) {
    const start = match.index ?? 0;
    if (start > last) parts.push(text.slice(last, start));
    const html = typeset(match[1].trim());
    // Typeset KaTeX output; a formula that cannot be typeset stays text (IR-917).
    parts.push(html === null ? match[0] : <span key={start} dangerouslySetInnerHTML={{ __html: html }} />);
    last = start + match[0].length;
  }
  if (last === 0) return text;
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}

/** Clamped to three lines, full text on `title`. No `cite`: it takes the source document's URL, which the record page is not. */
export function PassageQuote({ text, className = "" }: { text: string; className?: string }) {
  return (
    <blockquote
      title={text}
      className={
        "text-xs text-ink-quiet leading-relaxed break-words border-l-2 " +
        "border-[#6B0F12]/25 pl-2 italic " +
        className
      }
    >
      {withMathRendered(text)}
    </blockquote>
  );
}

/** What a reader is told when retrieval fell back to keyword matching (ADR-008). */
export function DegradedNotice({ subject }: { subject: "answer" | "summary" }) {
  return (
    <p className="mt-2 flex items-start gap-1.5 text-xs text-accent">
      <i className="fas fa-triangle-exclamation text-2xs mt-0.5" aria-hidden />
      <span>
        Found by keyword matching, not meaning — the search service was unavailable, so
        weigh this {subject} accordingly.
      </span>
    </p>
  );
}

/** What a reader is told when Paper Chat's answer left the paper (IR-298, ADR-026 §9): scope never widens silently. */
export function ScopeNotice() {
  return (
    <p className="mt-2 flex items-start gap-1.5 text-xs text-ink-quiet">
      <i className="fas fa-layer-group text-2xs mt-0.5" aria-hidden />
      <span>Searched all papers, not just the one open — you asked to widen the search.</span>
    </p>
  );
}

/** The standalone question retrieval searched with (IR-296). Never hidden: a wrong rewrite changes what was asked. */
export function ResolvedQuestionNotice({ question }: { question: string }) {
  return (
    <p className="mt-2 flex items-start gap-1.5 text-xs text-ink-quiet">
      <i className="fas fa-arrow-turn-down text-2xs mt-0.5" aria-hidden />
      <span>
        Searched for: <span className="italic text-ink-quiet">{question}</span>
      </span>
    </p>
  );
}

/** Shown when a stream never reached its terminal event (IR-328/329) --
 *  the text above is whatever arrived before the cutoff, live or replayed. */
export function PartialAnswerNotice() {
  return (
    <p className="mt-2 flex items-start gap-1.5 text-xs text-accent">
      <i className="fas fa-circle-half-stroke text-2xs mt-0.5" aria-hidden />
      <span>This answer was cut off before it finished — it may be incomplete.</span>
    </p>
  );
}
