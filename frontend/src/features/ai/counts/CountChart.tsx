import { Component, lazy, Suspense, useContext, useId, useMemo, useState, type ReactNode } from "react";
import { format, isValid, parseISO } from "date-fns";
import { SELECTED_SEGMENT } from "@/components/ui/highlightRoles";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { Select } from "@/components/ui/Select";
import { SkeletonBlock } from "@/components/ui/Skeleton";
import { useElementWidth } from "@/hooks/useElementWidth";
import { cn } from "@/lib/utils";
import { AskAboutContext } from "./askAbout";
import { breakdown, FEW, shareLabel, shownRows, type CountRow, type ExactCount, type RowOrder } from "./breakdown";
import { sliceFill, slices } from "./slices";

const CountPlot = lazy(() => import("./CountPlot"));

type View = "columns" | "line" | "pie" | "table";
const VIEWS: readonly { value: View; label: string; icon: string }[] = [
  { value: "columns", label: "Columns", icon: "fa-chart-column" },
  { value: "line", label: "Line", icon: "fa-chart-line" },
  { value: "pie", label: "Pie", icon: "fa-chart-pie" },
  { value: "table", label: "Table", icon: "fa-table" },
];

function Segments<T extends string>({ name, value, options, onChange }: {
  name: string; value: T; options: readonly { value: T; label: string; icon?: string }[]; onChange: (value: T) => void;
}) {
  return (
    <div role="group" aria-label={name} className="inline-flex rounded-control bg-disabled-surface p-0.5">
      {options.map((option) => (
        <button key={option.value} type="button" aria-pressed={value === option.value} onClick={() => onChange(option.value)}
          className={cn("inline-flex min-h-8 items-center justify-center gap-1.5 rounded-control px-2.5 text-small font-medium touch:min-h-11 touch:min-w-11",
            COLOUR_TRANSITION, FOCUS_RING, value === option.value ? SELECTED_SEGMENT : "text-ink-quiet hover:bg-selected")}>
          {option.icon && <i aria-hidden className={cn("fas text-label", option.icon)} />}
          <span className={option.icon && "sr-only reading-split:not-sr-only"}>{option.label}</span>
        </button>
      ))}
    </div>
  );
}

/** The table stands in for a chart that could not be loaded or drawn. */
class PlotBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? this.props.fallback : this.props.children; }
}

function CountTable({ rows, total, title, onSelect }: {
  rows: readonly CountRow[]; total: number; title: string; onSelect?: (row: CountRow) => void;
}) {
  const cell = "border-t border-divider py-2";
  return (
    <table className="w-full text-small">
      <caption className="sr-only">{title}</caption>
      <thead>
        <tr className="text-left text-label text-ink-quiet">
          <th scope="col" className="pb-1.5 font-medium">{title.replace("Papers by ", "").replace(/^./, (c) => c.toUpperCase())}</th>
          <th scope="col" className="pb-1.5 pl-4 text-right font-medium">Papers</th>
          <th scope="col" className="pb-1.5 pl-4 text-right font-medium">Share</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.label}>
            <th scope="row" className={cn(cell, "break-words text-left font-normal text-ink")}>
              {onSelect && row.question ? (
                <button type="button" title={row.question} onClick={() => onSelect(row)}
                  className={cn("rounded-control text-left underline decoration-divider underline-offset-4 hover:decoration-ink touch:min-h-11", FOCUS_RING)}>
                  <span className="sr-only">Ask about</span>{" "}{row.label}
                </button>
              ) : <span className={cn(row.missing && "text-ink-quiet")}>{row.label}</span>}
            </th>
            <td className={cn(cell, "pl-4 text-right font-semibold tabular-nums text-ink")}>{row.count.toLocaleString("en")}</td>
            <td className={cn(cell, "pl-4 text-right tabular-nums text-ink-quiet")}>{shareLabel(row.count, total)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** The slices by name: the colours are steps of one maroon, so the list carries the meaning. */
function SliceList({ rows, total, share, onSelect }: {
  rows: readonly CountRow[]; total: number; share: boolean; onSelect?: (row: CountRow) => void;
}) {
  return (
    <ul className="min-w-0 flex-1 basis-56 space-y-0.5 text-small">
      {rows.map((row, index) => {
        const { fill, fillOpacity } = sliceFill(index, row);
        const line = (
          <>
            <span aria-hidden className="mt-1 size-3 shrink-0 rounded-full" style={{ backgroundColor: fill, opacity: fillOpacity }} />
            <span className="min-w-0 flex-1 break-words text-ink">{row.label}</span>
            <span className="font-semibold tabular-nums text-ink">{share ? shareLabel(row.count, total) : row.count.toLocaleString("en")}</span>
          </>
        );
        const box = "flex w-full items-start gap-2 rounded-control px-2 py-1 text-left";
        return (
          <li key={row.label}>
            {onSelect && row.question
              ? <button type="button" title={row.question} onClick={() => onSelect(row)}
                className={cn(box, "hover:bg-selected touch:min-h-11", COLOUR_TRANSITION, FOCUS_RING)}>{line}</button>
              : <div className={box}>{line}</div>}
          </li>
        );
      })}
    </ul>
  );
}

function countedOn(at?: string): string {
  const date = at ? parseISO(at) : undefined;
  return date && isValid(date) ? ` · counted ${format(date, "d MMM yyyy")}` : "";
}

/** One exact count as a chart the reader can rearrange (IR-1441). */
export function CountChart({ count, countedAt }: { count: ExactCount; countedAt?: string }) {
  const titleId = useId();
  const ask = useContext(AskAboutContext);
  const data = useMemo(() => breakdown(count), [count]);
  const [view, setView] = useState<View>("columns");
  const [measure, setMeasure] = useState<"count" | "share">("count");
  const [chosenOrder, setOrder] = useState<RowOrder>(data.years ? "natural" : "count");
  const [all, setAll] = useState(false);
  const [note, setNote] = useState("");
  const [areaRef, width] = useElementWidth<HTMLDivElement>(120);

  const share = measure === "share";
  // A line only means something along time.
  const order = view === "line" ? "natural" : chosenOrder;
  const { rows, hidden } = shownRows(data, { order, all });
  const missing = data.rows.find((r) => r.missing);
  const drawn = view === "pie" ? slices(shownRows(data, { order: "count", all: true }).rows)
    : view === "line" ? rows.filter((r) => !r.missing) : rows;
  const long = data.rows.filter((r) => !r.missing).length > FEW;

  const select = ask ? (row: CountRow) => {
    if (row.question) setNote(ask(row.question) ? "Added to the message box. Edit it or send it."
      : "Your message box already has text, so nothing was added.");
  } : undefined;
  const table = <CountTable rows={rows} total={data.total} title={data.title} onSelect={select} />;

  return (
    <figure aria-labelledby={titleId} className="not-prose my-4 min-w-0 rounded-card border border-divider bg-surface p-4 [container:reading/inline-size]">
      <figcaption>
        <p id={titleId} className="text-body font-semibold text-ink">{data.title}</p>
        <p className="break-words text-small text-ink-quiet">{data.scope}{countedOn(countedAt)}</p>
      </figcaption>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Segments name="View" value={view} options={VIEWS.filter((v) => v.value !== "line" || data.years)} onChange={setView} />
        {view !== "table" && <Segments name="Show" value={measure} onChange={setMeasure}
          options={[{ value: "count", label: "Count" }, { value: "share", label: "Share" }]} />}
        {(view === "columns" || view === "table") && (
          <Select size="sm" aria-label="Order" value={order} onChange={(e) => setOrder(e.target.value as RowOrder)}>
            <option value="natural">{data.years ? "Oldest first" : "A to Z"}</option>
            <option value="count">Largest first</option>
          </Select>
        )}
      </div>

      <div ref={areaRef} className="mt-4 min-w-0">
        {view === "table" ? table : (
          <PlotBoundary fallback={<><p className="mb-2 text-small text-ink-quiet">The chart could not be drawn, so here are its numbers.</p>{table}</>}>
            <Suspense fallback={<SkeletonBlock className="h-72 w-full" />}>
              {width === 0 ? <SkeletonBlock className="h-72 w-full" /> : (
                <div className={cn("[&_:focus:not(:focus-visible)]:outline-none [&_svg:focus-visible]:-outline-offset-2", view === "pie" ? "flex flex-wrap items-center justify-center gap-6" : "overflow-x-auto overflow-y-hidden scrollbar-thin")}>
                  <CountPlot view={view} rows={drawn} total={data.total} share={share} names={!data.years} width={width}
                    label={`${data.title}. The Table view lists every value.`} onSelect={select} />
                  {view === "pie" && <SliceList rows={drawn} total={data.total} share={share} onSelect={select} />}
                </div>
              )}
            </Suspense>
          </PlotBoundary>
        )}
      </div>

      {view === "line" && missing && (
        <p className="mt-2 text-small text-ink-quiet">
          {missing.count.toLocaleString("en")} {missing.count === 1 ? "paper has" : "papers have"} no year recorded, so the line leaves {missing.count === 1 ? "it" : "them"} out.
        </p>
      )}
      {long && view !== "pie" && (
        <button type="button" aria-expanded={all} onClick={() => setAll((was) => !was)}
          className={cn("mt-2 min-h-9 rounded-control text-small font-medium text-accent hover:underline touch:min-h-11", FOCUS_RING)}>
          {all ? `Show ${data.years ? "the latest" : "the largest"} ${FEW}` : `Show all ${rows.filter((r) => !r.missing).length + hidden}`}
        </button>
      )}
      <p role="status" className={cn("text-small text-ink-quiet", note && "mt-2")}>{note}</p>
    </figure>
  );
}
