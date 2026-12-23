import { readBlock, type MdNode } from "../figures/placeFigures";
import type { ExactCount } from "./breakdown";

/**
 * Which counts an answer shows, and where (IR-1441).
 *
 * IRIS often counts by Area only to learn the names, so a stored count is not
 * a reason to draw it. One block of the answer has to name two of its groups;
 * the chart goes under that block.
 */
export const COUNT_ELEMENT = "iris-count";
export const MAX_COUNTS = 2;

const BLOCKS = new Set(["paragraph", "list", "table", "blockquote"]);
const fold = (text: string) =>
  ` ${text.toLowerCase().normalize("NFKC").replace(/(\d),(?=\d{3}\b)/g, "$1").replace(/[^\p{L}\p{N}]+/gu, " ").trim()} `;

/** How many of `values` the text names; "Engineering Education" does not also name "Engineering". */
export function namedGroups(text: string, values: readonly (string | number)[]): number {
  let rest = fold(text);
  let named = 0;
  for (const value of values.map((v) => fold(String(v)).trim()).sort((a, b) => b.length - a.length)) {
    if (!value) continue;
    const found = [` ${value} `, ` ${value}s `].filter((form) => rest.includes(form));
    if (found.length) named += 1;
    for (const form of found) rest = rest.split(form).join(" | ");
  }
  return named;
}

/** A remark plugin: each count goes once, under the first top-level block that names two of its groups. */
export function remarkCounts({ counts, most = MAX_COUNTS }: { counts: readonly ExactCount[]; most?: number }) {
  return (tree: MdNode) => {
    if (!counts.length || !tree.children) return;
    const placed: number[] = [];
    tree.children = tree.children.flatMap((block) => {
      if (!BLOCKS.has(block.type)) return [block];
      const { text } = readBlock(block);
      const about = counts.map((count, index) => ({
        index, count,
        named: namedGroups(text, count.groups.map((g) => g.value)),
        stated: fold(text).includes(` ${count.total} `),
      })).filter(({ index, named }) => named > 1 && !placed.includes(index))
        .sort((a, b) => Number(b.stated) - Number(a.stated) || b.named / b.count.groups.length - a.named / a.count.groups.length);
      const under: MdNode[] = [];
      for (const { index, count, stated } of about) {
        // Two counts by one field are two breakdowns only when the answer gives each its total.
        if (placed.length >= most || (!stated && placed.some((p) => counts[p].group_by === count.group_by))) continue;
        placed.push(index);
        under.push({ type: "irisCount", children: [], data: { hName: COUNT_ELEMENT, hProperties: { "data-count": String(index) } } });
      }
      return [block, ...under];
    });
  };
}
