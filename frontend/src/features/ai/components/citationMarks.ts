/**
 * Finds citation markers after Markdown is parsed (IR-1437).
 *
 * By then a formula and code are nodes of their own, so only ordinary text is
 * searched. Searching the raw text first turned `x[0]` in code and the `[3]`
 * of a cube root into links.
 */
export const CITATION_SCHEME = "iris-citation:";
export const PENDING = "pending";

/** Canonical, post-`parse_citations` markers: `[1]`, never `[1,2]` or `【1】`. */
const RESOLVED_MARKER = /\[(\d+)\]/g;

/** A citation-shaped span in raw streaming text -- mirrors (not shares code
 *  with) `_MARKER` in `apps/ai/answers/citations.py`. Display heuristic only. */
const STREAMING_MARKER =
  /\[\s*\d+(?:\s*,\s*\d+)*[^[\]【】［］\n]{0,64}\]|【\s*\d+(?:\s*,\s*\d+)*[^[\]【】［］\n]{0,64}】|［\s*\d+(?:\s*,\s*\d+)*[^[\]【】［］\n]{0,64}］/g;

interface MdastNode {
  type: string;
  value?: string;
  url?: string;
  children?: MdastNode[];
}

const text = (value: string): MdastNode => ({ type: "text", value });
const mark = (label: string, target: string): MdastNode =>
  ({ type: "link", url: `${CITATION_SCHEME}${target}`, children: [text(label)] });

/** The marker number a link's label is, when `[1](...)` was a citation followed by a parenthesis. */
function numbered(node: MdastNode): string | null {
  const [label, ...rest] = node.children ?? [];
  return node.type === "link" && !rest.length && label?.type === "text" && /^\d+$/.test(label.value ?? "")
    ? label.value! : null;
}

function split(value: string, streaming: boolean): MdastNode[] {
  const out: MdastNode[] = [];
  let last = 0;
  for (const match of value.matchAll(streaming ? STREAMING_MARKER : RESOLVED_MARKER)) {
    if (match.index > last) out.push(text(value.slice(last, match.index)));
    out.push(streaming ? mark("·", PENDING) : mark(match[1], match[1]));
    last = match.index + match[0].length;
  }
  if (last < value.length) out.push(text(value.slice(last)));
  return out;
}

/** A remark plugin: each marker in ordinary text becomes a link in {@link CITATION_SCHEME}. */
export function remarkCitations({ streaming }: { streaming: boolean }) {
  return (tree: MdastNode) => {
    const walk = (node: MdastNode) => {
      if (!node.children) return;
      node.children = node.children.flatMap((child) => {
        if (child.type === "text") return split(child.value ?? "", streaming);
        const number = numbered(child);
        if (number) return [streaming ? mark("·", PENDING) : mark(number, number), text(`(${child.url})`)];
        // A link cannot hold another link.
        if (child.type !== "link" && child.type !== "linkReference") walk(child);
        return [child];
      });
    };
    walk(tree);
  };
}
