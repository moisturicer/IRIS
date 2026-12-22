import { Bar, BarChart, CartesianGrid, Cell, LabelList, Line, LineChart, Pie, PieChart, Tooltip, XAxis, YAxis } from "recharts";
import type { CountRow } from "./breakdown";
import { shareLabel } from "./breakdown";
import { sliceFill } from "./slices";

const HEIGHT = 288;
/** A column never gets narrower than this; past it the plot scrolls. */
const YEAR_BAND = 44;
const NAME_BAND = 88;
const AXIS = 44;

const ACCENT = "rgb(var(--iris-accent))";
const QUIET = "rgb(var(--iris-ink-quiet))";
const RULE = "rgb(var(--iris-divider))";
const SURFACE = "rgb(var(--iris-surface))";
const TICK = { fill: QUIET, fontSize: 12 };

export interface CountPlotProps {
  view: "columns" | "line" | "pie";
  rows: readonly CountRow[];
  total: number;
  /** Show each group's share of the total instead of its count. */
  share: boolean;
  names: boolean;
  width: number;
  label: string;
  onSelect?: (row: CountRow) => void;
}

function Readout({ active, payload, total, selectable }: {
  active?: boolean; payload?: readonly { payload?: CountRow }[]; total: number; selectable: boolean;
}) {
  const row = active ? payload?.[0]?.payload : undefined;
  if (!row) return null;
  return (
    <div className="max-w-60 rounded-control border border-divider bg-overlay px-3 py-2 text-small shadow-card-md">
      <p className="break-words text-ink-quiet">{row.label}</p>
      <p className="font-semibold tabular-nums text-ink">
        {row.count.toLocaleString("en")} {row.count === 1 ? "paper" : "papers"}
        <span className="font-normal text-ink-quiet"> · {shareLabel(row.count, total)} of {total.toLocaleString("en")}</span>
      </p>
      {selectable && row.question && <p className="mt-0.5 text-label text-ink-quiet">Select to ask about these</p>}
    </div>
  );
}

/** A group's name under its column, wrapped inside the column's own width. */
function NameTick({ x = 0, y = 0, payload, band }: { x?: number; y?: number; payload?: { value: string }; band: number }) {
  return (
    <foreignObject x={Number(x) - band / 2} y={Number(y)} width={band} height={64}>
      <div className="text-center text-label leading-4 text-ink-quiet [overflow-wrap:anywhere]">{payload?.value}</div>
    </foreignObject>
  );
}

/** The Recharts drawing, in its own chunk so only an answer with a chart loads the library (IR-1441). */
export default function CountPlot({ view, rows, total, share, names, width, label, onSelect }: CountPlotProps) {
  const pick = (index: unknown) => {
    const row = rows[Number(index)];
    if (row?.question) onSelect?.(row);
  };
  const tooltip = (cursor: object | false) => (
    <Tooltip isAnimationActive={false} cursor={cursor} content={(p) => (
      <Readout active={p.active} payload={p.payload as readonly { payload?: CountRow }[]} total={total} selectable={!!onSelect} />)} />
  );
  const shown = (value: unknown) => (share ? shareLabel(Number(value), total) : Number(value).toLocaleString("en"));

  if (view === "pie") {
    const size = Math.min(width, 240);
    return (
      <PieChart width={size} height={size} aria-label={label} className={onSelect ? "cursor-pointer" : undefined}>
        <Pie data={[...rows]} dataKey="count" nameKey="label" outerRadius="96%" startAngle={90} endAngle={-270}
          stroke={SURFACE} strokeWidth={2} animationDuration={350} onClick={(_slice, index) => pick(index)}>
          {rows.map((row, index) => <Cell key={row.label} {...sliceFill(index, row)} />)}
        </Pie>
        {tooltip(false)}
      </PieChart>
    );
  }

  const plotWidth = Math.max(width, AXIS + rows.length * (names ? NAME_BAND : YEAR_BAND));
  const band = (plotWidth - AXIS) / rows.length;
  const frame = {
    width: plotWidth, height: HEIGHT, data: [...rows], "aria-label": label,
    margin: { top: 28, right: 0, bottom: 0, left: 0 },
    className: onSelect ? "cursor-pointer" : undefined,
    onClick: (state: { activeTooltipIndex?: unknown }) => { if (state?.activeTooltipIndex != null) pick(state.activeTooltipIndex); },
  };
  const axes = (
    <>
      <CartesianGrid vertical={false} stroke={RULE} />
      <XAxis dataKey="label" interval={0} tickLine={false} axisLine={{ stroke: QUIET }} height={names ? 72 : 32}
        padding={view === "line" ? { left: band / 2, right: band / 2 } : undefined}
        tick={names ? <NameTick band={band} /> : TICK} />
      <YAxis width={AXIS} allowDecimals={false} tickLine={false} axisLine={false} tick={TICK}
        tickFormatter={share ? (v: number) => `${Math.round((v / total) * 100)}%` : undefined} />
    </>
  );
  const values = <LabelList dataKey="count" position="top" offset={10} formatter={shown} fill="rgb(var(--iris-ink))" fontSize={13} fontWeight={600} />;

  return view === "line" ? (
    <LineChart {...frame}>
      {axes}
      {tooltip({ stroke: QUIET, strokeWidth: 1 })}
      <Line dataKey="count" type="linear" stroke={ACCENT} strokeWidth={2} animationDuration={350}
        dot={{ r: 5, fill: ACCENT, stroke: SURFACE, strokeWidth: 2 }} activeDot={{ r: 7, fill: ACCENT, stroke: SURFACE, strokeWidth: 2 }}>
        {values}
      </Line>
    </LineChart>
  ) : (
    <BarChart {...frame} barCategoryGap="14%">
      {axes}
      {tooltip({ fill: "rgb(var(--iris-selected) / 0.5)" })}
      <Bar dataKey="count" radius={[6, 6, 0, 0]} animationDuration={350}>
        {rows.map((row) => <Cell key={row.label} fill={row.missing ? QUIET : ACCENT} fillOpacity={row.missing ? 0.45 : 1} />)}
        {values}
      </Bar>
    </BarChart>
  );
}
