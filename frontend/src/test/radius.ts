/**
 * Off-scale corners and shadows (IR-1043; 01-design-system.md "Radius, shadow, spacing").
 * `rounded-control`, `rounded-card`, `rounded-dialog`, the tour-only `rounded-spotlight` (IR-1344),
 * `rounded-full` and `rounded-none` pass. Tailwind's own sizes (no longer generated, so they render square),
 * arbitrary radii and arbitrary shadows fail.
 */
const CORNER = "(?:-(?:t|b|l|r|tl|tr|bl|br|s|e|ss|se|es|ee))?";

/** Comments name the retired classes on purpose and say "rounded" as a word, so they are not scanned. */
export function withoutComments(source: string): string {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, " ")
    .replace(/(^|[^:"'`\\])\/\/.*$/gm, "$1");
}

const OFF_RADIUS = new RegExp(
  [
    // `rounded-lg`, `md:rounded-t-xl`: the default scale with a size.
    `(?<![\\w-])rounded${CORNER}-(?:sm|md|lg|xl|2xl|3xl)(?![\\w-])`,
    // `rounded-[3px]`, `before:rounded-bl-[14px]`.
    `(?<![\\w-])rounded${CORNER}-\\[[^\\]]*\\]`,
    // `rounded`, `rounded-t`: no size is the old DEFAULT.
    `(?<![\\w-])rounded${CORNER}(?![\\w-])`,
  ].join("|"),
  "g",
);

export function offRadiusClasses(source: string): string[] {
  const text = withoutComments(source);
  const found: string[] = [];
  for (const match of text.matchAll(OFF_RADIUS)) {
    const at = match.index ?? 0;
    // With no size the word could be a variable or prose, so it is a class only between separators in a string
    // or `@apply`.
    if (!/-(?:sm|md|lg|xl|2xl|3xl)$|\[/.test(match[0])) {
      const before = text[at - 1] ?? "";
      const after = text.slice(at + match[0].length);
      if (!/["'`\s]/.test(before) || !/^["'`\s;]/.test(after) || /^\s*[=,;)(.:?]/.test(after)) continue;
      if (/\b(?:const|let|var|return)\s+$/.test(text.slice(0, at))) continue;
    }
    found.push(match[0]);
  }
  return [...new Set(found)];
}

const ARBITRARY_SHADOW = /(?<![\w-])shadow-\[[^\]]*\]/g;

export function arbitraryShadowClasses(source: string): string[] {
  return [...new Set(withoutComments(source).match(ARBITRARY_SHADOW) ?? [])];
}
