import type { ChatCitation } from "@/types/ai";
import { hasCitationQuote } from "@/lib/citedPage";
import { CITATION_SCHEME } from "../components/citationMarks";

/**
 * Which figures an answer points at, and where they go (IR-293, ADR-056).
 *
 * A block points at a figure when it cites the figure's printed caption, or
 * names its number ("Fig. 5") while citing one paper. A match has to be the
 * only one; anything less shows nothing.
 */
export interface PaperFigure {
  id: number;
  page: number;
  caption: string;
}

export type FiguresByRecord = Readonly<Record<number, readonly PaperFigure[]>>;

/** The element a placed figure becomes; the model cannot write it, since raw HTML is dropped. */
export const FIGURE_ELEMENT = "iris-figure";
export const MAX_FIGURES = 3;

export interface MdNode {
  type: string;
  value?: string;
  url?: string;
  children?: MdNode[];
  data?: { hName: string; hProperties: Record<string, string> };
}

export const NUMBER = String.raw`[a-z]?\d+(?:[.-]\d+)*`;
/** "Fig. 5", "Figures 5, 6 and 7", but not another paper's kind of figure number. */
const MENTION = new RegExp(
  String.raw`(?<!supplementary |supplemental |extended data )\bfig(?:ure|\.)?(s)?\.?\s*(${NUMBER})((?:\s*(?:,|&|and|,\s*and)\s*${NUMBER}(?![\w%]))*)`,
  "gi",
);
const CAPTION = new RegExp(String.raw`^\W*fig(?:ure|\.)?\s*(${NUMBER})`, "i");

const canonical = (number: string) => number.toLowerCase().replace(/-/g, ".");
const squash = (text: string) => text.replace(/\s+/g, " ").trim();

/** The number printed in a caption, or null when it has none. */
export function captionNumber(caption: string): string | null {
  const found = CAPTION.exec(caption);
  return found ? canonical(found[1]) : null;
}

/** Every figure number named in `text`, in order. */
export function namedFigures(text: string): string[] {
  const out: string[] = [];
  for (const [, plural, first, rest] of text.matchAll(MENTION)) {
    out.push(canonical(first));
    // "Fig. 5 and 6 samples" is one figure; only "Figs." goes on to a list.
    if (plural) for (const more of rest.matchAll(new RegExp(NUMBER, "gi"))) out.push(canonical(more[0]));
  }
  return out;
}

const only = <T,>(found: readonly T[]): T | null => (found.length === 1 ? found[0] : null);

/** What one block says and cites. Code, formulas and link labels are not the answer naming a figure. */
export function readBlock(block: MdNode): { text: string; markers: number[] } {
  const markers: number[] = [];
  let text = "";
  const walk = (node: MdNode) => {
    if (node.type === "text") text += node.value ?? "";
    else if (node.type === "link") {
      if (node.url?.startsWith(CITATION_SCHEME)) markers.push(Number(node.url.slice(CITATION_SCHEME.length)));
      text += " ";
    } else node.children?.forEach(walk);
    // Neighbouring cells and list items are not one word.
    if (node.type === "tableCell" || node.type === "paragraph") text += " \n";
  };
  walk(block);
  return { text, markers };
}

interface Pointed {
  record: number;
  figure: PaperFigure;
  /** The citation of the caption itself; 0 when the answer only named the figure. */
  marker: number;
}

function pointedAt(block: MdNode, citations: readonly ChatCitation[], figures: FiguresByRecord): Pointed[] {
  const { text, markers } = readBlock(block);
  const cited = markers.flatMap((marker) => citations.find((c) => c.marker === marker) ?? []);
  const out: Pointed[] = [];
  for (const citation of cited) {
    const quote = hasCitationQuote(citation) ? squash(citation.text) : "";
    if (!quote) continue;
    const figure = only((figures[citation.record_id] ?? [])
      .filter((f) => f.page === citation.page && squash(f.caption) === quote));
    if (figure) out.push({ record: citation.record_id, figure, marker: citation.marker });
  }
  // A number means nothing until it is clear whose figure it is.
  const papers = (from: readonly ChatCitation[]) => [...new Set(from.map((c) => c.record_id))];
  const record = only(papers(cited.length ? cited : citations));
  if (record != null) {
    for (const number of namedFigures(text)) {
      const figure = only((figures[record] ?? []).filter((f) => captionNumber(f.caption) === number));
      if (figure) out.push({ record, figure, marker: 0 });
    }
  }
  return out;
}

/** A remark plugin, run after `remarkCitations`: a figure goes under the first block that points at it. */
export function remarkFigures({ citations, figures }: { citations: readonly ChatCitation[]; figures: FiguresByRecord }) {
  return (tree: MdNode) => {
    const shown = new Set<number>();
    const walk = (parent: MdNode) => {
      // A formula or code block has no children, and must not be given any.
      if (!parent.children) return;
      parent.children = parent.children.flatMap((child) => {
        if (child.type !== "paragraph" && child.type !== "table") {
          walk(child);
          return [child];
        }
        const under: MdNode[] = [];
        for (const { record, figure, marker } of pointedAt(child, citations, figures)) {
          if (shown.has(figure.id) || shown.size >= MAX_FIGURES) continue;
          shown.add(figure.id);
          under.push({
            type: "irisFigure",
            children: [],
            data: { hName: FIGURE_ELEMENT, hProperties: { "data-figure": `${record}:${figure.id}:${marker}` } },
          });
        }
        return [child, ...under];
      });
    };
    walk(tree);
  };
}
