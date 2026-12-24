/**
 * The Overview title's size steps down with its length, and again while the Overview is phone-width (IR-1264).
 * The title is never cut.
 */
export const TITLE_SHORT_MAX = 80;
export const TITLE_LONG_MAX = 160;

export type TitleSize = "short" | "long" | "very-long";

export function titleSize(title: string): TitleSize {
  const length = title.trim().length;
  if (length <= TITLE_SHORT_MAX) return "short";
  if (length <= TITLE_LONG_MAX) return "long";
  return "very-long";
}

const SIZE_CLASSES: Record<TitleSize, string> = {
  short: "text-4xl leading-[1.08] overview-roomy:text-5xl",
  long: "text-display leading-[1.18] overview-roomy:text-4xl overview-roomy:leading-[1.12]",
  "very-long": "text-2xl leading-[1.25] overview-roomy:text-3xl overview-roomy:leading-[1.18]",
};

export function titleSizeClasses(title: string): string {
  return SIZE_CLASSES[titleSize(title)];
}
