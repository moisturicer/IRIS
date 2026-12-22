import { render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { CountChart } from "./CountChart";

vi.mock("@/hooks/useElementWidth", () => ({ useElementWidth: () => [() => {}, 640] }));
vi.mock("./CountPlot", () => ({ default: () => { throw new Error("no chart"); } }));
afterEach(() => vi.restoreAllMocks());

it("shows the numbers as a table when the chart cannot be drawn", async () => {
  vi.spyOn(console, "error").mockImplementation(() => {});
  render(<CountChart count={{ total: 5, filters: {}, group_by: "record_type", ungrouped: 0,
    groups: [{ value: "Project", count: 3 }, { value: "Proposal", count: 2 }] }} />);
  expect(await screen.findByText("The chart could not be drawn, so here are its numbers.")).toBeInTheDocument();
  expect(screen.getByRole("table", { name: "Papers by record type" })).toHaveTextContent("Project360%");
});
