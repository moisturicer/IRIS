/** Discover's Proposals tab (ADR-032 §8, IR-1459), on the whole page. */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { recordsApi } from "@/api/records";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, waitFor, within } from "@/test/render";
import type { ProposalSummary } from "@/types/records";

import DiscoverPage from "./DiscoverPage";

const page = (results: unknown[], next: string | null = null, count = results.length) =>
  Promise.resolve({ data: { results, count, next, previous: null } }) as never;

vi.mock("@/api/records", () => ({
  recordsApi: Object.fromEntries(
    ["list", "forYou", "interests", "facets", "classifications", "pscedList", "recordTypes", "proposals"].map((name) => [name, vi.fn()]),
  ),
}));
vi.mock("@/api/accounts", () => ({ accountsApi: { colleges: vi.fn(() => Promise.resolve({ data: { results: [] } })) } }));

function proposal(id: number, title: string, over: Partial<ProposalSummary> = {}): ProposalSummary {
  return {
    id, title, abstract: `About ${title.toLowerCase()}.`, classification_name: "Engineering", authors: ["Ana Sample"],
    pipeline_status: "in_review", status_label: "Proposal · In development — not institutionally approved research", ...over,
  };
}
const RIVER = proposal(1, "River level sensors");
const MANGO = proposal(2, "Mango drying", { classification_name: "Agriculture" });

/** The server: every word must match, and the Area too. */
let open: ProposalSummary[];
const AREA: Record<string, string> = { "5": "Engineering", "6": "Agriculture" };

beforeEach(() => {
  vi.resetAllMocks();
  open = [RIVER, MANGO];
  vi.mocked(recordsApi.list).mockImplementation(() => page([]));
  vi.mocked(recordsApi.recordTypes).mockImplementation(() => page([]));
  vi.mocked(recordsApi.pscedList).mockImplementation(() => page([]));
  vi.mocked(recordsApi.facets).mockResolvedValue({ data: { years: [] } } as never);
  vi.mocked(recordsApi.interests).mockResolvedValue({ data: { classifications: [], psced: [] } } as never);
  vi.mocked(recordsApi.classifications).mockImplementation(() => page([{ id: 5, name: "Engineering" }, { id: 6, name: "Agriculture" }]));
  vi.mocked(recordsApi.proposals).mockImplementation(({ search = "", classification } = {}) => page(open.filter((item) =>
    search.split(" ").every((word) => `${item.title} ${item.abstract}`.toLowerCase().includes(word))
    && (!classification || item.classification_name === AREA[classification]))));
});

async function openTab() {
  const view = renderScreen(<DiscoverPage />);
  await userEvent.click(await screen.findByRole("tab", { name: "Proposals" }));
  return view;
}
const titles = async () =>
  (await within(await screen.findByRole("list", { name: "Open proposals" })).findAllByRole("heading")).map((h) => h.textContent);
const search = (text: string) => userEvent.type(screen.getByRole("textbox", { name: "Search records" }), text);

describe("the Proposals tab", () => {
  it("isn't drawn when no proposal is open", async () => {
    open = [];
    renderScreen(<DiscoverPage />);
    await waitFor(() => expect(recordsApi.proposals).toHaveBeenCalled());
    await screen.findByText("Nothing has been published yet.");
    expect(screen.queryByRole("tab")).not.toBeInTheDocument();
  });

  it("isn't drawn, and nothing says so, when that can't be read", async () => {
    vi.mocked(recordsApi.proposals).mockRejectedValue(new Error("offline"));
    renderScreen(<DiscoverPage />);
    await screen.findByText("Nothing has been published yet.");
    expect(screen.queryByRole("tab")).not.toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("arrives without rebuilding what is already on screen", async () => {
    let answer!: (value: unknown) => void;
    vi.mocked(recordsApi.proposals).mockReturnValueOnce(new Promise((resolve) => { answer = resolve; }) as never);
    renderScreen(<DiscoverPage />);
    const shown = await screen.findByText("Nothing has been published yet.");
    answer({ data: { results: [RIVER], count: 1, next: null, previous: null } });
    await screen.findByRole("tab", { name: "Proposals" });
    expect(shown).toBeInTheDocument();
  });

  it("opens on the Proposals tab when UniLink links to it", async () => {
    renderScreen(<DiscoverPage />, { route: "/?tab=proposals" });
    expect(await screen.findByRole("tab", { name: "Proposals", selected: true })).toBeInTheDocument();
    expect(await titles()).toEqual([RIVER.title, MANGO.title]);
  });

  it("opens by keyboard, and arrow keys move between the tabs", async () => {
    renderScreen(<DiscoverPage />);
    const proposals = await screen.findByRole("tab", { name: "Proposals" });
    const research = screen.getByRole("tab", { name: "Research", selected: true });
    research.focus();
    await userEvent.keyboard("{ArrowRight}");
    expect(proposals).toHaveFocus();
    expect(proposals).toHaveAttribute("aria-selected", "true");
    expect(await titles()).toEqual([RIVER.title, MANGO.title]);
    await userEvent.keyboard("{ArrowLeft}");
    expect(research).toHaveFocus();
    expect(screen.queryByRole("list", { name: "Open proposals" })).not.toBeInTheDocument();
  });

  it("lists each open proposal as a card that opens", async () => {
    const { container } = await openTab();
    expect(await titles()).toEqual([RIVER.title, MANGO.title]);
    await expectNoBlockingA11yViolations(container);
    await userEvent.click(screen.getByRole("button", { name: RIVER.title }));
    expect(within(screen.getByRole("dialog", { name: RIVER.title })).getByText(RIVER.abstract)).toBeInTheDocument();
  });

  it("finds by the words in the search box, and by Area", async () => {
    await openTab();
    await search("the river");
    await waitFor(() => expect(recordsApi.proposals).toHaveBeenLastCalledWith(expect.objectContaining({ search: "river" })));
    expect(await titles()).toEqual([RIVER.title]);
    await userEvent.clear(screen.getByRole("textbox", { name: "Search records" }));
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Area" }), "Agriculture");
    await waitFor(async () => expect(await titles()).toEqual([MANGO.title]));
  });

  it("says when nothing matches, keeps the tab, and shows all again", async () => {
    await openTab();
    await search("volcano");
    expect(await screen.findByRole("heading", { name: "No open proposal matches" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Proposals", selected: true })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Show all proposals" }));
    expect(await titles()).toEqual([RIVER.title, MANGO.title]);
  });

  it("loads the next page, and keeps what is shown when that fails", async () => {
    vi.mocked(recordsApi.proposals).mockImplementation(({ page: wanted } = {}) =>
      wanted === 2 ? Promise.reject(new Error("offline")) : page([RIVER], "next", 2));
    await openTab();
    await userEvent.click(await screen.findByRole("button", { name: "Load more" }));
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(await titles()).toEqual([RIVER.title]);
    vi.mocked(recordsApi.proposals).mockImplementation(() => page([MANGO], null, 2));
    await userEvent.click(screen.getByRole("button", { name: "Load more" }));
    await waitFor(async () => expect(await titles()).toEqual([RIVER.title, MANGO.title]));
    expect(screen.queryByRole("button", { name: "Load more" })).not.toBeInTheDocument();
  });

  it("offers Try again when the list doesn't load, or isn't a list", async () => {
    await openTab();
    vi.mocked(recordsApi.proposals).mockResolvedValue({ data: { results: {}, count: 1 } } as never);
    await search("river");
    await userEvent.click(await screen.findByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("heading", { name: "We couldn't load proposals" })).toBeInTheDocument();
  });
});
