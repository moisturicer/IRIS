/** The numbers stand in for a chart that could not be loaded (IR-1450). */
import { render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ValueChart } from "./ValueChart";

vi.mock("@/hooks/useElementWidth", () => ({ useElementWidth: () => [() => {}, 640] }));
vi.mock("./ValuePlot", () => { throw new Error("offline"); });
afterEach(() => vi.restoreAllMocks());

it("shows the table when the drawing cannot be loaded", async () => {
  vi.spyOn(console, "error").mockImplementation(() => {});
  render(<ValueChart papers={1} cite={(n) => <sup key={n}>{n}</sup>} data={{ row_name: "System", columns: ["Speedup"], unit: "×", chart_only: true,
    rows: [{ label: "A", values: ["1.30"], citations: [1] }, { label: "B", values: ["2"], citations: [1] }] }} />);
  expect(await screen.findByText("The chart could not be drawn, so here are its numbers.")).toBeInTheDocument();
  expect(within(screen.getByRole("table")).getByRole("cell", { name: "1.30×" })).toBeInTheDocument();
});
