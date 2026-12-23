import { Bar, BarChart, CartesianGrid, LabelList, Line, LineChart, ReferenceLine, Tooltip, XAxis, YAxis } from "recharts";
import { NameTick } from "../counts/NameTick";
import { SERIES } from "./series";
import { withUnit, type StatedRow, type StatedValues } from "./statedValues";

const HEIGHT = 288;
/** Room for one character of a value printed above its column; past it the plot scrolls. */
const CHARACTER = 7.5;
/** The share of a row's band its columns fill. */
const FILLED = 0.8;
const NAME_BAND = 88;
const AXIS = 52;

const QUIET = "rgb(var(--iris-ink-quiet))";
const RULE = "rgb(var(--iris-divider))";
const SURFACE = "rgb(var(--iris-surface))";
const TICK = { fill: QUIET, fontSize: 12 };

type Drawn = { row: StatedRow; label: string; at: number } & Record<`v${number}`, number>;

function Readout({ active, payload, data }: {
  active?: boolean; payload?: readonly { payload?: Drawn }[]; data: StatedValues;
}) {
  const row = active ? payload?.[0]?.payload?.row : undefined;
  if (!row) return null;
  return (
    <div className="max-w-60 rounded-control border border-divider bg-overlay px-3 py-2 text-small shadow-card-md">
      <p className="break-words text-ink-quiet">{row.label}</p>
      {data.columns.map((name, n) => (
        <p key={name} className="text-ink">
          <span className="font-semibold tabular-nums">{withUnit(row.values[n], data.unit)}</span>
          <span className="text-ink-quiet"> {name}</span>
        </p>
      ))}
    </div>
  );
}

/** The Recharts drawing of a checked table, in the chunk only an answer with a chart loads (IR-1450). */
export default function ValuePlot({ data, view, width, label }: {
  data: StatedValues; view: "columns" | "line"; width: number; label: string;
}) {
  const drawn = data.rows.map((row) => ({
    row, label: row.label, at: Number(row.at), ...Object.fromEntries(row.values.map((v, n) => [`v${n}`, Number(v)])),
  })) as Drawn[];
  const longest = Math.max(...data.rows.flatMap((row) => row.values.map((v) => withUnit(v, data.unit, true).length)));
  const column = Math.max(32, longest * CHARACTER + 6);
  const plotWidth = Math.max(width, AXIS + data.rows.length * Math.max(NAME_BAND, column * data.columns.length / FILLED));
  const band = (plotWidth - AXIS) / data.rows.length;
  const frame = { height: HEIGHT, data: drawn, "aria-label": label, margin: { top: 28, right: 0, bottom: 0, left: 0 } };
  const grid = <CartesianGrid vertical={false} stroke={RULE} />;
  // Starts at zero, so the heights compare.
  const values = <YAxis width={AXIS} domain={[(low: number) => Math.min(0, low), "auto"]} niceTicks="snap125" tickLine={false} axisLine={false}
    tick={TICK} tickFormatter={(v: number) => withUnit(v.toLocaleString("en"), data.unit, true)} />;
  const readout = (cursor: object) => <Tooltip isAnimationActive={false} cursor={cursor} content={(p) => (
    <Readout active={p.active} payload={p.payload as readonly { payload?: Drawn }[]} data={data} />)} />;
  const zero = drawn.some((row) => data.columns.some((_, n) => row[`v${n}`] < 0)) && <ReferenceLine y={0} stroke={QUIET} />;

  if (view === "line") {
    return (
      <LineChart {...frame} width={width} margin={{ ...frame.margin, right: 28 }}>
        {grid}
        <XAxis dataKey="at" type="number" domain={["dataMin", "dataMax"]} ticks={drawn.map((d) => d.at)} tick={TICK}
          tickFormatter={(at: number) => drawn.find((d) => d.at === at)?.label ?? ""} minTickGap={8}
          tickLine={false} axisLine={{ stroke: QUIET }} height={32} padding={{ left: 28, right: 0 }} />
        {values}
        {zero}
        {readout({ stroke: QUIET, strokeWidth: 1 })}
        {data.columns.map((name, n) => {
          const { fill, stroke, dash } = SERIES[n];
          const dot = { fill, stroke: n === 2 ? stroke : SURFACE, strokeWidth: 2, strokeDasharray: "0" };
          return <Line key={name} dataKey={`v${n}`} name={name} type="linear" stroke={stroke} strokeWidth={2}
            strokeDasharray={dash} animationDuration={350} dot={{ r: 5, ...dot }} activeDot={{ r: 7, ...dot }} />;
        })}
      </LineChart>
    );
  }
  return (
    <BarChart {...frame} width={plotWidth} barCategoryGap={`${(1 - FILLED) * 50}%`} barGap={2}>
      {grid}
      <XAxis dataKey="label" interval={0} tickLine={false} axisLine={{ stroke: QUIET }} height={72} tick={<NameTick band={band} />} />
      {values}
      {zero}
      {readout({ fill: "rgb(var(--iris-selected) / 0.5)" })}
      {data.columns.map((name, n) => {
        const { fill, stroke, strokeWidth } = SERIES[n];
        return (
          <Bar key={name} dataKey={`v${n}`} name={name} fill={fill} stroke={stroke} strokeWidth={strokeWidth}
            radius={[4, 4, 0, 0]} maxBarSize={96} animationDuration={350}>
            <LabelList dataKey={(entry: unknown) => withUnit((entry as Drawn).row.values[n], data.unit, true)}
              position="top" offset={8} fill="rgb(var(--iris-ink))" fontSize={13} fontWeight={600} />
          </Bar>
        );
      })}
    </BarChart>
  );
}
