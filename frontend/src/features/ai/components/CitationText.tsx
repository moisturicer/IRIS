import { Children, createContext, useContext, type ComponentPropsWithoutRef, type ReactNode } from "react";
import { Link } from "react-router-dom";
import ReactMarkdown, { defaultUrlTransform } from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeHighlight from "rehype-highlight";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import type { ChatCitation } from "@/types/ai";
import type { ExactCount } from "../counts/breakdown";
import { CountChart } from "../counts/CountChart";
import { COUNT_ELEMENT, MAX_COUNTS, remarkCounts } from "../counts/placeCounts";
import { AnswerFigure } from "../figures/AnswerFigure";
import { FIGURE_ELEMENT, remarkFigures } from "../figures/placeFigures";
import { RecordFiguresContext } from "../figures/recordFigures";
import { VALUES_ELEMENT, remarkValues } from "../values/placeValues";
import type { StatedValues } from "../values/statedValues";
import { ValueChart } from "../values/ValueChart";
import { hasCitationQuote, openCitationLabel, useCitationLink } from "@/lib/citedPage";
import { CITATION_SCHEME, PENDING, remarkCitations } from "./citationMarks";
import { remarkLimitMath } from "./mathLimit";
import { nestLists } from "./listIndent";
import { breakLongRuns } from "./runLimit";

/**
 * An answer's text with citation markers rendered as inline chips (IR-329).
 *
 * The trick: turn `[1]` into a link in the `iris-citation:` scheme once the
 * markdown is parsed (`remarkCitations`), then intercept that scheme in a
 * custom `a` renderer -- a link is already inline, unlike splitting across
 * several `<ReactMarkdown>` calls.
 *
 * While streaming, markers may still be raw/unparsed (lenticular, multi-
 * number); `parse_citations` only canonicalizes to `[n]` once the stream ends.
 */

/** A paper named in «guillemets» that the reader can open. */
const PAPER_SCHEME = "iris-paper:";
/** `react-markdown` sanitizes unknown link schemes away by default -- pass
 *  ours through, everything else still gets the library's own sanitizing. */
function urlTransform(url: string): string {
  return url.startsWith(CITATION_SCHEME) || url.startsWith(PAPER_SCHEME) ? url : defaultUrlTransform(url);
}

/** «Title» becomes a link to that paper's overview, for the papers the server matched. */
function linkPapers(text: string, papers: readonly { title: string; record_id: number }[]): string {
  const byTitle = new Map(papers.map(p => [p.title.trim().toLowerCase(), p.record_id]));
  // The guillemets mark a title for the answer checks; the reader sees the title alone.
  return text.replace(/«([^«»\n]{3,300})»/g, (_whole, title: string) => {
    const id = byTitle.get(title.trim().toLowerCase());
    return id ? `[${title.replace(/[[\]]/g, "\\$&")}](${PAPER_SCHEME}${id})` : title;
  }).replace(/[«»]/g, "");
}

/** A marker still streaming in, not yet resolved to a citation. */
function CitationPlaceholder() {
  return (
    <span
      aria-hidden
      className="inline-block w-[7px] h-[7px] rounded-full bg-divider align-middle mx-0.5 animate-pulse motion-reduce:animate-none"
    />
  );
}

/**
 * A resolved citation, as a small clickable pill sitting inline in the text.
 *
 * `page` is the AI Overview's form (IR-434, IR-569): its marker is a page
 * number, so it reads as one -- "p8", at the size of the type around it -- the
 * way a reader would cite a page, instead of an 8px digit in a dot.
 */
/**
 * One citation mark for chat and the AI Overview alike (IR-1306): a small
 * superscript in Binding Maroon, like a reference in a printed paper, with no
 * fill. Pointer or focus underlines it on a faint maroon wash. "p12" in the
 * Overview, a number in chat.
 */
const CITATION_CHIP =
  "relative mx-px rounded-control px-0.5 align-super text-[0.68em] font-semibold leading-none tabular-nums " +
  "text-accent no-underline decoration-accent/50 underline-offset-2 " +
  "transition-colors duration-150 hover:bg-action/[0.07] hover:underline focus-visible:underline motion-reduce:transition-none";

function CitationChip({ citation, page = false }: { citation: ChatCitation; page?: boolean }) {
  const { to, state, pageContext } = useCitationLink(citation);
  // The Overview cites a page as a whole, and says so (IR-578).
  const label =
    openCitationLabel(citation, hasCitationQuote(citation) ? undefined : "the source") +
    (pageContext ? ", page context" : "");
  return (
    <Link
      to={to}
      // The citation itself, regions included -- so the paper view can draw
      // the highlight without a second fetch (IR-335). See
      // `citationNavigationState`'s own doc for the graceful fallback. Inside
      // Paper Chat it also says so, which keeps the conversation (IR-355),
      // and the answer it came from rides in the address (IR-578).
      state={state}
      title={label}
      aria-label={label}
      className={CITATION_CHIP}
    >
      {page ? `p${citation.marker}` : citation.marker}
    </Link>
  );
}

/**
 * An outside address, shown as text and never clickable (IR-1172): paper text can
 * steer the model into writing a link that carries the reader's words off-site.
 */
function ExternalAddress({ href, children }: { href: string; children?: ReactNode }) {
  const label = Children.toArray(children).filter((c) => typeof c === "string").join("");
  const shown = href.replace(/^mailto:/, "");
  return (
    <span>
      {label === shown ? null : <>{children} (</>}
      <span className="break-all text-ink-quiet">{shown}</span>
      {label === shown ? null : ")"}
    </span>
  );
}

/** The papers a placed figure is drawn from. Read from context so the element keeps its identity between renders. */
const AnswerCitations = createContext<{ citations: readonly ChatCitation[]; titled: boolean }>({ citations: [], titled: true });

function PlacedFigure({ "data-figure": placed = "" }: { "data-figure"?: string }) {
  const figures = useContext(RecordFiguresContext);
  const { citations, titled } = useContext(AnswerCitations);
  const [record, id, marker] = placed.split(":").map(Number);
  const figure = figures[record]?.find((f) => f.id === id);
  if (!figure) return null;
  const quoted = citations.find((c) => c.record_id === record && hasCitationQuote(c));
  return (
    <AnswerFigure
      record={record}
      figure={figure}
      title={titled && quoted && hasCitationQuote(quoted) ? quoted.record_title : undefined}
      citation={citations.find((c) => c.marker === marker)}
    />
  );
}

/** The counts a placed chart is drawn from, read from context for the same reason. */
const AnswerCounts = createContext<{ counts: readonly ExactCount[]; countedAt?: string }>({ counts: [] });

function PlacedCount({ "data-count": placed }: { "data-count"?: string }) {
  const { counts, countedAt } = useContext(AnswerCounts);
  const count = counts[Number(placed)];
  return count ? <CountChart count={count} countedAt={countedAt} /> : null;
}

/** The checked tables a placed chart is drawn from (IR-1450). */
const AnswerValues = createContext<readonly StatedValues[]>([]);

function PlacedValues({ "data-values": placed }: { "data-values"?: string }) {
  const { citations } = useContext(AnswerCitations);
  const data = useContext(AnswerValues)[Number(placed)];
  if (!data) return null;
  const cited = (marker: number) => citations.find((c) => c.marker === marker);
  const papers = new Set(data.rows.flatMap((row) => row.citations).map((n) => cited(n)?.record_id).filter((id) => id !== undefined));
  return (
    <ValueChart data={data} papers={papers.size} cite={(marker) => {
      const citation = cited(marker);
      return citation ? <CitationChip key={marker} citation={citation} /> : null;
    }} />
  );
}

const NO_COUNTS: readonly ExactCount[] = [];
const NO_VALUES: readonly StatedValues[] = [];

/** The elements react-markdown is asked to draw that are not HTML. */
const PLACED_COMPONENTS = { [FIGURE_ELEMENT]: PlacedFigure, [COUNT_ELEMENT]: PlacedCount, [VALUES_ELEMENT]: PlacedValues } as object;

interface CitationTextProps {
  text: string;
  citations: ChatCitation[];
  /** True while this message is still streaming in -- see the module doc. */
  streaming?: boolean;
  /** Markers are page numbers (the AI Overview): show them as "p8". */
  pageMarkers?: boolean;
  /** Papers named in the text that link to their overview. */
  papers?: readonly { title: string; record_id: number }[];
  /** Exact breakdowns behind the text, drawn under the block that names their groups. */
  counts?: readonly ExactCount[];
  countedAt?: string;
  /** Tables of the text whose values were checked, each drawn as a chart with it or in its place. */
  stated?: readonly StatedValues[];
  className?: string;
}

export function CitationText({ text, citations, streaming = false, pageMarkers = false, papers = [], counts = NO_COUNTS, countedAt, stated = NO_VALUES, className }: CitationTextProps) {
  const figures = useContext(RecordFiguresContext);
  const byMarker = new Map(citations.map((citation) => [citation.marker, citation]));

  function CitationLink({ href, children }: ComponentPropsWithoutRef<"a">) {
    // `react-markdown` blanks a link whose scheme it refuses (`javascript:`,
    // `data:`, ...). An `<a href="">` would still be a live link back to this
    // page in a new tab, so the words stay and the link goes (IR-917).
    if (!href) return <span>{children}</span>;

    if (href.startsWith(PAPER_SCHEME)) {
      return (
        <Link to={`/records/${href.slice(PAPER_SCHEME.length)}`}
          className="font-medium text-accent decoration-accent/30 underline-offset-2 hover:underline">
          {children}
        </Link>
      );
    }

    if (!href.startsWith(CITATION_SCHEME)) return <ExternalAddress href={href}>{children}</ExternalAddress>;

    const key = href.slice(CITATION_SCHEME.length);
    if (key === PENDING) return <CitationPlaceholder />;

    const citation = byMarker.get(Number(key));
    // An unresolved or invented marker resolves to nothing -- no visible
    // gap, no dangling chip (IR-329).
    if (!citation) return null;

    return <CitationChip citation={citation} page={pageMarkers} />;
  }

  return (
    <AnswerCitations.Provider value={{ citations, titled: !pageMarkers }}>
    <AnswerCounts.Provider value={{ counts, countedAt }}>
    <AnswerValues.Provider value={stated}>
    <div className={className}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath, remarkLimitMath, [remarkCitations, { streaming }], [remarkFigures, { citations, figures }], [remarkValues, { values: stated }],
          [remarkCounts, { counts, most: Math.max(0, MAX_COUNTS - stated.length) }]]}
        rehypePlugins={[rehypeHighlight, rehypeKatex]}
        components={{
          ...PLACED_COMPONENTS,
          a: CitationLink,
          // A model-invented image would look like a figure that failed to load.
          img: () => null,
          // A wide table scrolls inside the bubble instead of widening it.
          table: ({ children }) => (
            <div className="overflow-x-auto">
              <table>{children}</table>
            </div>
          ),
        }}
        urlTransform={urlTransform}
      >
        {linkPapers(nestLists(breakLongRuns(text)), streaming ? [] : papers)}
      </ReactMarkdown>
    </div>
    </AnswerValues.Provider>
    </AnswerCounts.Provider>
    </AnswerCitations.Provider>
  );
}
