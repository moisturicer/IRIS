/**
 * The Areas a picker offers (IR-1397): every unretired one, plus a retired one already chosen. Discover's
 * filter is not a picker and lists them all.
 */
import type { Classification } from "@/types/records";

export function choosableAreas<T extends Pick<Classification, "id" | "retired">>(
  areas: readonly T[], kept: Iterable<number | null | undefined> = [],
): T[] {
  const keep = new Set(Array.from(kept, Number));
  return areas.filter((area) => !area.retired || keep.has(area.id));
}
