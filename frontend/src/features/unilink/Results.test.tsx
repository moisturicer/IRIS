/** What a search found: gaps, teams and papers (IR-1458, part 2). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Route, Routes } from "react-router-dom";

import { unilinkApi } from "@/api/unilink";
import type { Submission } from "@/types/unilink";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, within } from "@/test/render";

import SubmissionPage from "./SubmissionPage";
import { GAP, makeMatch, makePaper, makeSubmission, OFFER, THEY_NEED, THEY_OFFER } from "./unilinkFixture";

vi.mock("@/api/unilink", () => ({ unilinkApi: { get: vi.fn(), submit: vi.fn(), remove: vi.fn() } }));

async function open(over: Partial<Submission>) {
  vi.mocked(unilinkApi.get).mockResolvedValue({ data: makeSubmission({ state: "done", ...over }) } as never);
  const view = renderScreen(<Routes><Route path="/unilink/:id" element={<SubmissionPage />} /></Routes>, { route: "/unilink/one" });
  await screen.findByRole("heading", { level: 1, name: "Flood warnings" });
  return view;
}
const list = (name: string) => screen.getByRole("list", { name });
const heading = (name: string) => screen.queryByRole("heading", { name });

const HAVE = "Teams that may have what you need";
const WANT = "Teams that may want what you have";

beforeEach(() => { vi.resetAllMocks(); });

describe("gaps", () => {
  it("shows them as questions, with the sentence that raised each, while teams are still being looked for", async () => {
    await open({ state: "matching", gaps: [GAP], offers: [OFFER] });
    const gaps = within(list("Questions about your project"));
    expect(gaps.getByRole("heading", { name: GAP.question })).toBeInTheDocument();
    expect(within(gaps.getByRole("figure")).getByRole("blockquote")).toHaveTextContent(GAP.quote);
    expect(screen.getByRole("listitem", { current: "step" })).toHaveTextContent("Looking for teams and papers");
    expect(heading("No match yet")).not.toBeInTheDocument();
    expect(heading("Published papers")).not.toBeInTheDocument();
  });

  it("says so when there are none", async () => {
    await open({ gaps: [], offers: [], matches: [], papers: [] });
    expect(screen.getByText(/No clear gaps found/)).toBeInTheDocument();
    expect(screen.queryByText(/questions above/)).not.toBeInTheDocument();
  });
});

describe("teams", () => {
  it("shows a team's reason, concern, field and both sentences", async () => {
    const { container } = await open({ gaps: [GAP], offers: [OFFER], matches: [makeMatch({ other_field: true })], papers: [makePaper()] });
    const team = within(list(HAVE));
    expect(team.getByRole("heading", { name: "Scour around bridge piers" })).toBeInTheDocument();
    expect(team.getByText("Ben Sample, Cora Sample · Engineering")).toBeInTheDocument();
    expect(team.getByText("From another field")).toBeInTheDocument();
    const [yours, theirs] = team.getAllByRole("figure");
    expect(yours).toHaveTextContent(`You wrote“${THEY_OFFER.your_quote}”`);
    expect(theirs).toHaveTextContent(`They wrote“${THEY_OFFER.their_quote}”`);
    expect(team.getByText(THEY_OFFER.reason)).toHaveTextContent(/^Why it may fit in part:/);
    expect(team.getByText(THEY_OFFER.concern)).toHaveTextContent(/^Check first:/);
    await expectNoBlockingA11yViolations(container);
  });

  it("doesn't mark a team from the same field", async () => {
    await open({ gaps: [GAP], offers: [], matches: [makeMatch()], papers: [] });
    expect(screen.queryByText("From another field")).not.toBeInTheDocument();
  });

  it("keeps teams that may want what you have apart, in their own words only", async () => {
    const wants = makeMatch({ pairs: [THEY_NEED], proposal: { ...makeMatch().proposal, id: 41, title: "Crop water use" } });
    await open({ gaps: [GAP], offers: [OFFER], matches: [makeMatch(), wants], papers: [] });
    expect(within(list(HAVE)).queryByText("Crop water use")).not.toBeInTheDocument();
    const team = within(list(WANT));
    expect(team.getByRole("heading", { name: "Crop water use" })).toBeInTheDocument();
    expect(team.getAllByRole("figure")[1]).toHaveTextContent(THEY_NEED.their_quote);
    expect(team.queryByText(/missing|lack|need/i)).not.toBeInTheDocument();
  });

  it("shows a team that fits both ways once", async () => {
    await open({ gaps: [GAP], offers: [OFFER], matches: [makeMatch({ pairs: [THEY_NEED, THEY_OFFER] })], papers: [] });
    expect(screen.getAllByRole("heading", { name: "Scour around bridge piers" })).toHaveLength(1);
    expect(within(list(HAVE)).getByRole("heading", { name: "They may also want what you have" })).toBeInTheDocument();
    expect(heading(WANT)).not.toBeInTheDocument();
  });

  it("opens the team's proposal card from its title, and returns to it", async () => {
    await open({ gaps: [GAP], offers: [], matches: [makeMatch()], papers: [] });
    expect(screen.queryByText("A study of bridges in flood season.")).not.toBeInTheDocument();
    const title = screen.getByRole("button", { name: "Scour around bridge piers" });
    await userEvent.click(title);
    const card = within(screen.getByRole("dialog", { name: "Scour around bridge piers" }));
    expect(card.getByText("A study of bridges in flood season.")).toBeInTheDocument();
    expect(card.getByText("Proposal · In development — not institutionally approved research")).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(title).toHaveFocus();
  });

  it("says No match yet when nothing fits, and keeps the gaps", async () => {
    await open({ gaps: [GAP], offers: [], matches: [], papers: [] });
    expect(heading("No match yet")).toBeInTheDocument();
    expect(heading(GAP.question)).toBeInTheDocument();
  });
});

describe("papers", () => {
  it("marks each as could build on or related, never as continuing it", async () => {
    await open({
      gaps: [GAP], offers: [], matches: [],
      papers: [makePaper(), makePaper({ label: "related", paper_quote: "", project_quote: "", paper: { id: 71, title: "River maps", authors: [], year: null } })],
    });
    const papers = within(list("Published papers"));
    const [first, second] = papers.getAllByRole("listitem");
    expect(within(first).getByRole("link", { name: "Short-range flood nowcasting" })).toHaveAttribute("href", "/records/70");
    expect(within(first).getByText("Could build on")).toBeInTheDocument();
    expect(within(second).getByText("Related")).toBeInTheDocument();
    expect(papers.queryByText(/continue/i)).not.toBeInTheDocument();
  });

  it("says so when there are none", async () => {
    await open({ gaps: [GAP], offers: [], matches: [], papers: [] });
    expect(screen.getByText("No paper in IRIS was close enough to show.")).toBeInTheDocument();
  });
});

it("keeps what was found when a search stopped before the papers", async () => {
  await open({ state: "failed", reason: "busy", gaps: [GAP], offers: [], matches: [makeMatch()], papers: null });
  expect(screen.getByText(/What was found before it stopped is below\./)).toBeInTheDocument();
  expect(list(HAVE)).toBeInTheDocument();
  expect(heading("Published papers")).not.toBeInTheDocument();
});

it("leaves out a part of the wrong shape and keeps the rest", async () => {
  await open({ gaps: [GAP], offers: [], matches: { oops: 1 } as never, papers: [makePaper()] });
  expect(heading(GAP.question)).toBeInTheDocument();
  expect(list("Published papers")).toBeInTheDocument();
});
