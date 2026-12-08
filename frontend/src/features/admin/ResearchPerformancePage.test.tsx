/**
 * The System Admin's Research performance page (IR-1388). Queries go through
 * the accessible tree, by role and accessible name.
 */
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, within } from "@/test/render";

import ResearchPerformancePage from "./ResearchPerformancePage";

const get = vi.fn();
vi.mock("@/api/performance", () => ({ performanceApi: { get: (year: number | null) => get(year) } }));

const row = (name: string, published: number, extra: Partial<Record<string, number | null>> = {}) => ({
  name, papers: published, published_papers: published, papers_in_review: 0, ip_flagged: 0, commercialization_flagged: 0,
  median_days_to_publish: null, measured: 0, ...extra,
});

const REPORT = {
  year: null, years: [2025, 2024], papers: 6, min_measured: 5,
  colleges: [
    { id: 5, ...row("College of Computer Studies", 4, { papers_in_review: 1, ip_flagged: 2, median_days_to_publish: 41.5, measured: 6 }),
      departments: [{ id: 27, ...row("Computer Science", 3) }, { id: 28, ...row("Information Technology", 2) }] },
    { id: 1, ...row("College of Engineering and Architecture", 1), departments: [{ id: 2, ...row("Civil Engineering", 1) }] },
  ],
  no_department: row("No department on file", 1),
};

beforeEach(() => {
  get.mockReset().mockResolvedValue({ data: REPORT });
});

describe("ResearchPerformancePage", () => {
  it("lists colleges in ranked order with their departments beneath", async () => {
    renderScreen(<ResearchPerformancePage />);

    const table = await screen.findByRole("table", { name: "Research performance by college and department" });
    const heads = within(table).getAllByRole("rowheader").map((h) => h.textContent);
    expect(heads).toEqual([
      "College of Computer Studies", "Computer Science", "Information Technology",
      "College of Engineering and Architecture", "Civil Engineering", "No department on file",
    ]);
    const ccs = within(table).getByRole("row", { name: /^College of Computer Studies/ });
    expect(within(ccs).getAllByRole("cell").map((c) => c.textContent)).toEqual(["4", "1", "2", "0", "41.5"]);
  });

  it("says when a median has too few papers behind it", async () => {
    renderScreen(<ResearchPerformancePage />);

    const table = await screen.findByRole("table");
    const civil = within(table).getByRole("row", { name: /^Civil Engineering/ });
    expect(civil).toHaveTextContent("Too few (0 of 5)");
  });

  it("explains how papers are counted before the table", async () => {
    renderScreen(<ResearchPerformancePage />);
    await screen.findByRole("table");

    expect(screen.getByText(/department totals can add up to more than the number of papers/)).toBeInTheDocument();
    expect(screen.getByText("6 papers counted.")).toBeInTheDocument();
  });

  it("narrows to a year", async () => {
    const user = userEvent.setup();
    renderScreen(<ResearchPerformancePage />);
    await screen.findByRole("table");

    get.mockResolvedValue({ data: { ...REPORT, year: 2024, papers: 2 } });
    await user.selectOptions(screen.getByRole("combobox", { name: "Year completed" }), "2024");

    expect(get).toHaveBeenLastCalledWith(2024);
    expect(await screen.findByText("2 papers counted, completed in 2024.")).toBeInTheDocument();
  });

  it("says so when there is nothing to count", async () => {
    get.mockResolvedValue({ data: { ...REPORT, papers: 0, colleges: [], no_department: null } });
    renderScreen(<ResearchPerformancePage />);

    expect(await screen.findByText("No papers to count.")).toBeInTheDocument();
  });

  it("has no blocking accessibility violations", async () => {
    renderScreen(<ResearchPerformancePage />);
    await screen.findByRole("table");

    await expectNoBlockingA11yViolations(document.body);
  });
});
