/**
 * Which Areas a picker offers (IR-1397): every Area RDCO hasn't retired, plus
 * any retired one the paper, Call or reader already has, so keeping it is
 * still possible. Discover's filter is not a picker and lists them all.
 */
import type { Classification } from "@/types/records";

export function choosableAreas<T extends Pick<Classification, "id" | "retired">>(
  areas: readonly T[], kept: Iterable<number | null | undefined> = [],
): T[] {
  const keep = new Set(Array.from(kept, Number));
  return areas.filter((area) => !area.retired || keep.has(area.id));
}
