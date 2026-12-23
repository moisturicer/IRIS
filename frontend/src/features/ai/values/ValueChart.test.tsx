/** A checked table reaches the reader as a chart, under the table or in its place (IR-1450). */
import { MemoryRouter } from "react-router-dom";
import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import type { ChatCitation } from "@/types/ai";
import { CitationText } from "../components/CitationText";
import type { ExactCount } from "../counts/breakdown";
import type { StatedValues } from "./statedValues";

// jsdom lays nothing out, so the width is given.
vi.mock("@/hooks/useElementWidth", () => ({ useElementWidth: () => [() => {}, 640] }));

const speedups: StatedValues = { row_name: "Compared with", columns: ["Lowest load", "Highest load"], unit: "×", chart_only: false,
  rows: [{ label: "FA-CLI", values: ["1.31", "1.48"], citations: [1] }, { label: "H3", values: ["1.56", "3.30"], citations: [1] }] };
const years: StatedValues = { row_name: "Year", columns: ["Latency"], unit: "ms", chart_only: false, rows: ["2019", "2020", "2023"]
  .map((label, n) => ({ label, at: label, values: [String(1030 - n)], citations: [1] })) };
const TABLE = "| Compared with | Lowest load | Highest load |\n|---|---|---|\n| **FA-CLI** [1] | 1.31× | 1.48× |\n| H3 [1] | $1.56\\times$ | 3.30x |";
const YEARS = "| Year | Latency |\n|---|---|\n| 2019 [1] | 1,030 ms |\n| 2020 [1] | 1,029 ms |\n| 2023 [1] | 1,028 ms |";
const cite = (marker: number, record_id: number) => ({ marker, record_id, page: 9, text: "quoted", record_title: "HBFlex", chunk_id: marker }) as unknown as ChatCitation;

const show = (text: string, stated: StatedValues[], counts: ExactCount[] = [], citations = [cite(1, 57)]) =>
  render(<MemoryRouter><CitationText text={text} citations={citations} stated={stated} counts={counts} /></MemoryRouter>);
const choose = (name: string) => userEvent.click(screen.getByRole("button", { name }));
const cells = (table: HTMLElement) => within(table).getAllByRole("row").slice(1)
  .map((row) => within(row).getAllByRole("cell").map((cell) => cell.textContent));
const drawn = (container: HTMLElement, selector: string) => vi.waitFor(() => {
  const found = container.querySelectorAll(selector);
  expect(found.length).toBeGreaterThan(0);
  return found;
});

// Load the chart library before the clock of any one test starts.
beforeAll(async () => { await import("./ValuePlot"); });
// Reduced motion, so a chart is drawn at once.
beforeEach(() => vi.stubGlobal("matchMedia", () => ({ matches: true, addEventListener() {}, removeEventListener() {} })));
afterEach(() => vi.unstubAllGlobals());

describe("a table of values a paper states", () => {
  it("keeps the table and draws its columns side by side under it", async () => {
    const { container } = show(`Speedups:\n\n${TABLE}\n\nDone.`, [speedups]);
    const figure = screen.getByRole("figure", { name: "Lowest load, Highest load" });
    expect(screen.getByRole("table").compareDocumentPosition(figure)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(await drawn(container, ".recharts-bar")).toHaveLength(2);
    expect(await drawn(container, ".recharts-bar-rectangle path")).toHaveLength(4);
    expect(within(figure).getByRole("list", { name: "Columns" })).toHaveTextContent("Lowest loadHighest load");
    // The value as the paper prints it, not 3.3.
    await vi.waitFor(() => expect(figure).toHaveTextContent("3.30×"));
  });

  it("says where the values come from and keeps the citation", () => {
    show(TABLE, [speedups]);
    const caption = screen.getByRole("figure").querySelector("figcaption") as HTMLElement;
    expect(caption).toHaveTextContent("Values as stated in the paper, in ×");
    expect(within(caption).getByRole("link")).toHaveAttribute("href", expect.stringContaining("/records/57"));
  });

  it("says papers when the rows cite more than one", () => {
    const two = { ...speedups, rows: [speedups.rows[0], { ...speedups.rows[1], citations: [2] }] };
    show(TABLE.replace("H3 [1]", "H3 [2]"), [two], [], [cite(1, 57), cite(2, 58)]);
    expect(screen.getByText(/Values as stated in the papers/)).toBeInTheDocument();
  });

  it("takes the table's place when the reader asked for only the chart, and still lists the values", async () => {
    show(`Speedups:\n\n${TABLE}`, [{ ...speedups, chart_only: true }]);
    expect(screen.queryByRole("table")).toBeNull();
    await choose("Table");
    const table = screen.getByRole("table", { name: "Lowest load, Highest load" });
    expect(cells(table)).toEqual([["1.31×", "1.48×"], ["1.56×", "3.30×"]]);
    expect(within(table).getAllByRole("link")).toHaveLength(2);
  });

  it("offers a line only for years or increasing rows, and never a pie", async () => {
    const { container, unmount } = show(YEARS, [years]);
    await choose("Line");
    expect(await drawn(container, ".recharts-line-curve")).toHaveLength(1);
    expect(screen.queryByRole("list", { name: "Columns" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Pie" })).toBeNull();
    unmount();
    show(TABLE, [speedups]);
    expect(screen.queryByRole("button", { name: "Line" })).toBeNull();
  });

  it("starts its columns at zero", async () => {
    const { container } = show(YEARS, [years]);
    const [lowest] = await drawn(container, ".recharts-yAxis-tick-labels .recharts-cartesian-axis-tick-label");
    expect(lowest).toHaveTextContent(/^0$/);
  });

  it("shows every column's value on hover", async () => {
    const { container } = show(TABLE, [speedups]);
    const [chart] = await drawn(container, ".recharts-wrapper");
    fireEvent.mouseMove(chart, { clientX: 500, clientY: 100 });
    await vi.waitFor(() => expect(container.querySelector(".recharts-tooltip-wrapper")).toHaveTextContent("3.30× Highest load"));
  });

  it.each([
    ["another value", TABLE.replace("1.48×", "1.49×")],
    ["another row", TABLE.replace("H3", "H4")],
    ["a row fewer", TABLE.split("\n").slice(0, 3).join("\n")],
    ["no table", "HBFlex is 1.31× and 1.48× faster than FA-CLI."],
  ])("is not drawn for an answer with %s", (_name, text) => {
    show(text, [{ ...speedups, chart_only: true }]);
    expect(screen.queryByRole("figure")).toBeNull();
  });

  it("draws at most two charts in one answer, counts included", () => {
    const count: ExactCount = { total: 6, filters: {}, group_by: "year", ungrouped: 0, groups: [{ value: 2024, count: 2 }, { value: 2025, count: 4 }] };
    const text = `${TABLE}\n\n${YEARS}\n\nThere were 2 in 2024 and 4 in 2025.`;
    const { unmount } = show(text, [speedups, years], [count]);
    expect(screen.getAllByRole("figure")).toHaveLength(2);
    unmount();
    show(text, [speedups], [count]);
    expect(screen.getAllByRole("figure").map((f) => f.querySelector("p")?.textContent)).toEqual(["Lowest load, Highest load", "Papers by completion year"]);
  });

  it.each(["Columns", "Line", "Table"])("has no blocking accessibility problem as %s", async (view) => {
    const { container } = show(YEARS, [{ ...years, chart_only: true }]);
    await choose(view);
    if (view !== "Table") await drawn(container, "svg.recharts-surface");
    await expectNoBlockingA11yViolations(container);
  });
});
