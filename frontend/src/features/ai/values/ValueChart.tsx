import { lazy, Suspense, useId, useState, type ReactNode } from "react";
import { SkeletonBlock } from "@/components/ui/Skeleton";
import { useElementWidth } from "@/hooks/useElementWidth";
import { cn } from "@/lib/utils";
import { PlotBoundary, Segments } from "../counts/chartParts";
import { SERIES } from "./series";
import { withUnit, type StatedValues } from "./statedValues";

const ValuePlot = lazy(() => import("./ValuePlot"));

type View = "columns" | "line" | "table";
const VIEWS: readonly { value: View; label: string; icon: string }[] = [
  { value: "columns", label: "Columns", icon: "fa-chart-column" },
  { value: "line", label: "Line", icon: "fa-chart-line" },
  { value: "table", label: "Table", icon: "fa-table" },
];

function ValueTable({ data, title, cite }: { data: StatedValues; title: string; cite: (marker: number) => ReactNode }) {
  const cell = "border-t border-divider py-2";
  return (
    <div className="overflow-x-auto scrollbar-thin">
      <table className="w-full text-small">
        <caption className="sr-only">{title}</caption>
        <thead>
          <tr className="text-left text-label text-ink-quiet">
            <th scope="col" className="pb-1.5 font-medium">{data.row_name || "Name"}</th>
            {data.columns.map((name) => <th key={name} scope="col" className="pb-1.5 pl-4 text-right font-medium">{name}</th>)}
          </tr>
        </thead>
        <tbody>
          {data.rows.map((row) => (
            <tr key={row.label}>
              <th scope="row" className={cn(cell, "break-words text-left font-normal text-ink")}>{row.label} {row.citations.map(cite)}</th>
              {row.values.map((value, n) => (
                <td key={data.columns[n]} className={cn(cell, "whitespace-nowrap pl-4 text-right font-semibold tabular-nums text-ink")}>
                  {withUnit(value, data.unit)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Which column of the table each kind of mark stands for. */
function Legend({ columns }: { columns: readonly string[] }) {
  return (
    <ul aria-label="Columns" className="flex flex-wrap gap-x-4 gap-y-1 text-small text-ink">
      {columns.map((name, n) => {
        const { fill, stroke, strokeWidth } = SERIES[n];
        return (
          <li key={name} className="flex min-w-0 items-center gap-2">
            <svg aria-hidden width="12" height="12" className="shrink-0">
              <rect x={strokeWidth / 2} y={strokeWidth / 2} width={12 - strokeWidth} height={12 - strokeWidth} rx="2"
                fill={fill} stroke={stroke} strokeWidth={strokeWidth} />
            </svg>
            <span className="min-w-0 break-words">{name}</span>
          </li>
        );
      })}
    </ul>
  );
}

/** A table of values a paper states, as a chart (IR-1450). `cite` draws the answer's own citation mark. */
export function ValueChart({ data, papers, cite }: {
  data: StatedValues; papers: number; cite: (marker: number) => ReactNode;
}) {
  const titleId = useId();
  const [view, setView] = useState<View>("columns");
  const [areaRef, width] = useElementWidth<HTMLDivElement>(120);
  const title = data.columns.join(", ");
  const markers = [...new Set(data.rows.flatMap((row) => row.citations))];
  const ordered = data.rows.every((row) => row.at !== undefined);
  const table = <ValueTable data={data} title={title} cite={cite} />;

  return (
    <figure aria-labelledby={titleId} className="not-prose my-4 min-w-0 rounded-card border border-divider bg-surface p-4 [container:reading/inline-size]">
      <figcaption>
        <p id={titleId} className="break-words text-body font-semibold text-ink">{title}</p>
        <p className="text-small text-ink-quiet">
          Values as stated in the {papers > 1 ? "papers" : "paper"}{data.unit && `, in ${data.unit}`} {markers.map(cite)}
        </p>
      </figcaption>
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2">
        <Segments name="View" value={view} options={VIEWS.filter((v) => v.value !== "line" || ordered)} onChange={setView} />
        {view !== "table" && data.columns.length > 1 && <Legend columns={data.columns} />}
      </div>
      <div ref={areaRef} className="mt-4 min-w-0">
        {view === "table" ? table : (
          <PlotBoundary fallback={<><p className="mb-2 text-small text-ink-quiet">The chart could not be drawn, so here are its numbers.</p>{table}</>}>
            <Suspense fallback={<SkeletonBlock className="h-72 w-full" />}>
              {width === 0 ? <SkeletonBlock className="h-72 w-full" /> : (
                <div className="overflow-x-auto overflow-y-hidden scrollbar-thin [&_:focus:not(:focus-visible)]:outline-none [&_svg:focus-visible]:-outline-offset-2">
                  <ValuePlot data={data} view={view} width={width} label={`${title}. The Table view lists every value.`} />
                </div>
              )}
            </Suspense>
          </PlotBoundary>
        )}
      </div>
    </figure>
  );
}
