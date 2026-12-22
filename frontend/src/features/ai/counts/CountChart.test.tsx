import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { AskAboutContext, type AskAbout } from "./askAbout";
import type { ExactCount } from "./breakdown";
import { CountChart } from "./CountChart";

// jsdom lays nothing out, so the width is given.
vi.mock("@/hooks/useElementWidth", () => ({ useElementWidth: () => [() => {}, 640] }));

const years: ExactCount = { total: 23, filters: {}, group_by: "year", ungrouped: 2,
  groups: [{ value: 2022, count: 4 }, { value: 2023, count: 2 }, { value: 2025, count: 15 }] };
const areas: ExactCount = { total: 78, filters: {}, group_by: "classification", ungrouped: 0,
  groups: Array.from({ length: 12 }, (_, i) => ({ value: `Area ${String.fromCharCode(65 + i)}`, count: i + 1 })) };

const show = (count: ExactCount, ask: AskAbout | null = null) =>
  render(<AskAboutContext.Provider value={ask}><CountChart count={count} countedAt="2026-12-22T03:00:00Z" /></AskAboutContext.Provider>);
const choose = (name: string) => userEvent.click(screen.getByRole("button", { name }));
const tableRows = () => within(screen.getByRole("table")).getAllByRole("row").slice(1)
  .map((row) => [within(row).getByRole("rowheader"), ...within(row).getAllByRole("cell")].map((c) => c.textContent));
const drawn = (container: HTMLElement, selector: string) => vi.waitFor(() => {
  const found = container.querySelectorAll(selector);
  expect(found.length).toBeGreaterThan(0);
  return found;
});

// Load the chart library before the clock of any one test starts.
beforeAll(async () => { await import("./CountPlot"); });
// Reduced motion, so a chart is drawn at once.
beforeEach(() => vi.stubGlobal("matchMedia", () => ({ matches: true, addEventListener() {}, removeEventListener() {} })));
afterEach(() => vi.unstubAllGlobals());

describe("a count as a chart", () => {
  it("says what was counted and when", () => {
    show(years);
    const figure = screen.getByRole("figure", { name: "Papers by completion year" });
    expect(figure).toHaveTextContent("23 papers you can see · counted 22 Dec 2026");
  });

  it("opens as columns, one for each year that has papers", async () => {
    const { container } = show(years);
    expect(await drawn(container, ".recharts-bar-rectangle path")).toHaveLength(4);
    expect(container.querySelector("svg.recharts-surface")).toHaveTextContent("2024");
  });

  it("offers a line for years only, and says who it leaves out", async () => {
    const { container, unmount } = show(years);
    await choose("Line");
    expect(await drawn(container, ".recharts-line-curve")).toHaveLength(1);
    expect(screen.getByText("2 papers have no year recorded, so the line leaves them out.")).toBeInTheDocument();
    expect(screen.queryByRole("combobox", { name: "Order" })).toBeNull();
    unmount();
    show(areas);
    expect(screen.queryByRole("button", { name: "Line" })).toBeNull();
  });

  it("gathers the smallest groups of a pie, and names every slice beside it", async () => {
    const { container } = show(areas);
    await choose("Pie");
    expect(await drawn(container, ".recharts-pie-sector")).toHaveLength(6);
    const slices = within(screen.getByRole("list")).getAllByRole("listitem").map((li) => li.textContent);
    expect(slices).toEqual(["Area L12", "Area K11", "Area J10", "Area I9", "Area H8", "Other (7)28"]);
    await choose("Share");
    expect(screen.getByRole("list")).toHaveTextContent("Area L15%");
  });

  it("lists every value as a table, in the order asked for", async () => {
    show(years);
    await choose("Table");
    expect(tableRows()).toEqual([["2022", "4", "17%"], ["2023", "2", "9%"], ["2024", "0", "0%"], ["2025", "15", "65%"], ["Not recorded", "2", "9%"]]);
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Order" }), "Largest first");
    expect(tableRows().map(([label]) => label)).toEqual(["2025", "2022", "2023", "2024", "Not recorded"]);
  });

  it("shows ten groups until asked for all", async () => {
    show(areas);
    await choose("Table");
    expect(tableRows()).toHaveLength(10);
    await choose("Show all 12");
    expect(tableRows()).toHaveLength(12);
    await choose("Show the largest 10");
    expect(tableRows()).toHaveLength(10);
  });

  it("has no blocking accessibility problem in any view", async () => {
    const { container } = show(years, () => true);
    for (const view of ["Columns", "Line", "Pie", "Table"]) {
      await choose(view);
      if (view !== "Table") await drawn(container, "svg.recharts-surface");
      await expectNoBlockingA11yViolations(container);
    }
  });
});

describe("asking about a group", () => {
  it("offers the count's question from the table, and says it was not sent", async () => {
    const ask = vi.fn(() => true);
    show(years, ask);
    await choose("Table");
    await choose("Ask about 2025");
    expect(ask).toHaveBeenCalledWith("Which papers were completed in 2025?");
    expect(screen.getByRole("status")).toHaveTextContent("Added to the message box. Edit it or send it.");
    expect(screen.queryByRole("button", { name: "Ask about 2024" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Ask about Not recorded" })).toBeNull();
  });

  it("says so when the reader's own text was kept", async () => {
    show(years, () => false);
    await choose("Table");
    await choose("Ask about 2025");
    expect(screen.getByRole("status")).toHaveTextContent("Your message box already has text, so nothing was added.");
  });

  it("works from a slice too", async () => {
    const ask = vi.fn(() => true);
    const { container } = show(years, ask);
    await choose("Pie");
    fireEvent.click((await drawn(container, ".recharts-pie-sector"))[0]);
    expect(ask).toHaveBeenCalledWith("Which papers were completed in 2025?");
  });

  it("is not offered where there is no message box", async () => {
    show(years);
    await choose("Table");
    expect(screen.queryByRole("button", { name: /Ask about/ })).toBeNull();
  });
});
