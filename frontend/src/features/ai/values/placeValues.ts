import type { MdNode } from "../figures/placeFigures";
import { CITATION_SCHEME } from "../components/citationMarks";
import type { StatedValues } from "./statedValues";

/** The element a checked table's chart becomes (IR-1450); the model cannot write it, since raw HTML is dropped. */
export const VALUES_ELEMENT = "iris-values";

const fold = (text: string) => text.toLowerCase().normalize("NFKC").replace(/[^\p{L}\p{N}]+/gu, " ").trim();

function cellText(node: MdNode): string {
  if (node.type === "link" && node.url?.startsWith(CITATION_SCHEME)) return "";
  return node.value ?? node.children?.map(cellText).join("") ?? "";
}

/** Whether `table` is the one `values` was read from: the same rows, holding the same numbers. */
function matches(table: MdNode, values: StatedValues): boolean {
  const rows = (table.children ?? []).slice(1);
  return rows.length === values.rows.length && rows.every((row, n) => {
    const [label, ...cells] = (row.children ?? []).map(cellText);
    const numbers: string[] = cells.join(" | ").replace(/(\d),(?=\d{3})/g, "$1").match(/\d+(?:\.\d+)?/g) ?? [];
    return fold(label ?? "") === fold(values.rows[n].label)
      && values.rows[n].values.every((value) => numbers.includes(value.replace("-", "")));
  });
}

/**
 * A remark plugin, run after `remarkCitations`: a chart goes under its own table,
 * or in its place when the reader asked for only the chart.
 */
export function remarkValues({ values }: { values: readonly StatedValues[] }) {
  return (tree: MdNode) => {
    if (!values.length || !tree.children) return;
    const placed = new Set<number>();
    tree.children = tree.children.flatMap((block) => {
      if (block.type !== "table") return [block];
      const index = values.findIndex((v, n) => !placed.has(n) && matches(block, v));
      if (index < 0) return [block];
      placed.add(index);
      const chart: MdNode = { type: "irisValues", children: [],
        data: { hName: VALUES_ELEMENT, hProperties: { "data-values": String(index) } } };
      return values[index].chart_only ? [chart] : [block, chart];
    });
  };
}
