/** The looser ideas under the main results (IR-1458, part 3). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Route, Routes } from "react-router-dom";

import { unilinkApi } from "@/api/unilink";
import type { Consideration } from "@/types/unilink";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, within } from "@/test/render";

import SubmissionPage from "./SubmissionPage";
import { GAP, makeIdea, makePaper, makeSubmission } from "./unilinkFixture";

vi.mock("@/api/unilink", () => ({ unilinkApi: { get: vi.fn(), submit: vi.fn(), remove: vi.fn() } }));

async function open(more: Consideration[]) {
  vi.mocked(unilinkApi.get).mockResolvedValue({
    data: makeSubmission({ state: "done", gaps: [GAP], offers: [], matches: [], papers: [makePaper()], more }),
  } as never);
  const view = renderScreen(<Routes><Route path="/unilink/:id" element={<SubmissionPage />} /></Routes>, { route: "/unilink/one" });
  await screen.findByRole("heading", { level: 1, name: "Flood warnings" });
  return view;
}
const ideas = () => within(screen.getByRole("list", { name: "More to consider" })).getAllByRole("listitem");
const numbered = (count: number) => Array.from({ length: count }, (_, i) => makeIdea({ id: i, question: `Question ${i + 1}?` }));

beforeEach(() => { vi.resetAllMocks(); });

describe("its own section", () => {
  it("comes after the main results and says these are looser ideas", async () => {
    const { container } = await open([makeIdea()]);
    const headings = screen.getAllByRole("heading", { level: 2 }).map((heading) => heading.textContent);
    expect(headings).toEqual(["Questions about your project", "No match yet", "Published papers", "More to consider", "What you sent"]);
    expect(screen.getByText(/Looser ideas that may not apply to you/)).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("isn't drawn when there is nothing to put in it", async () => {
    await open([]);
    expect(screen.queryByRole("heading", { name: "More to consider" })).not.toBeInTheDocument();
  });
});

describe("Show all", () => {
  it("shows the first five, then every one, generic ones included", async () => {
    await open(numbered(8));
    expect(ideas().map((idea) => idea.textContent)).toEqual(
      [1, 2, 3, 4, 5].map((n) => `Question ${n}?Common to most projects`));
    await userEvent.click(screen.getByRole("button", { name: "Show all 8", expanded: false }));
    expect(ideas()).toHaveLength(8);
    await userEvent.click(screen.getByRole("button", { name: "Show fewer", expanded: true }));
    expect(ideas()).toHaveLength(5);
  });

  it("isn't offered for five or fewer", async () => {
    await open(numbered(5));
    expect(ideas()).toHaveLength(5);
    expect(screen.queryByRole("button", { name: /Show/ })).not.toBeInTheDocument();
  });
});

describe("what backs each idea", () => {
  it.each<[string, Partial<Consideration>, string]>([
    ["names similar projects", { found_by: "similar", type: "data", seen_in: [{ id: 1, title: "River maps" }, { id: 2, title: "Dam study" }] },
      "Data · Seen in similar projects: River maps; Dam study"],
    ["still says so when none of them can be shown any more", { found_by: "similar" }, "Similar projects usually need this"],
    ["says when it is common", { found_by: "general" }, "Common to most projects"],
    ["quotes the sentence a need came from", { found_by: "general", quote: "We will install gauges." }, "You wrote“We will install gauges.”"],
  ])("%s", async (_name, over, backing) => {
    await open([makeIdea(over)]);
    expect(ideas()[0]).toHaveTextContent(`Who will look after it once the project ends?${backing}`);
  });

  it("words an offer as a possibility, with the sentence that suggests it", async () => {
    await open([makeIdea({ kind: "offer", found_by: "likely", text: "a trained model", question: "", quote: "We will train a model." })]);
    expect(ideas()[0]).toHaveTextContent("You may be able to offer: a trained modelYou wrote“We will train a model.”");
  });
});
