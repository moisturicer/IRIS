/** What a search found: the cards, the sidebar and the cited sentences (IR-1458, IR-1469). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryRouter, RouterProvider } from "react-router-dom";

import { unilinkApi } from "@/api/unilink";
import type { Consideration, Submission } from "@/types/unilink";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { render, screen, userEvent, waitFor, within } from "@/test/render";

import SubmissionPage from "./SubmissionPage";
import { GAP, IDEA, makeIdea, makeMatch, makePaper, makeSubmission, OFFER, OWN, THEY_NEED, THEY_OFFER } from "./unilinkFixture";

vi.mock("@/api/unilink", () => ({ unilinkApi: { get: vi.fn(), submit: vi.fn(), remove: vi.fn() } }));

const TEAM = "Scour around bridge piers";
const TEXT = { have: OFFER.quote, need: "We need a drone." };
const withTheirWords = makeMatch({ proposal: { ...makeMatch().proposal, abstract: `A study of bridges in flood season. ${THEY_OFFER.their_quote}` } });

async function open(over: Partial<Submission>, address = "/unilink/one") {
  vi.mocked(unilinkApi.get).mockResolvedValue({ data: makeSubmission({ state: "done", ...TEXT, ...over }) } as never);
  const router = createMemoryRouter(
    [{ path: "/unilink", element: <h1>Start</h1> }, { path: "/unilink/:id", element: <SubmissionPage /> }], { initialEntries: [address] });
  const view = render(<RouterProvider router={router} />);
  await screen.findByRole("heading", { level: 1 });
  return { router, ...view };
}
const found = (over: Partial<Submission> = {}) => ({ gaps: [GAP], offers: [OFFER], matches: [makeMatch()], papers: [makePaper()], more: [], ...over });
const sidebar = (name = "Your plan") => within(screen.getByRole("complementary", { name }));
const list = (name: string) => within(screen.getByRole("list", { name }));
const title = () => screen.getByRole("heading", { level: 1 });
const marked = () => document.querySelector("mark");

beforeEach(() => { vi.resetAllMocks(); vi.stubGlobal("scrollTo", vi.fn()); });

describe("the cards", () => {
  it("name what fits and how well, whose proposal it is, and that it isn't approved research", async () => {
    const { container } = await open(found({ matches: [makeMatch({ other_field: true })], gaps: [GAP, { ...GAP, id: 2 }] }));
    expect(list("Teams that may fit").getByRole("list", { name: "What fits" })).toHaveTextContent(/^Partly fits your needObserved water levels$/);
    const card = within(list("Teams that may fit").getByRole("article", { name: TEAM }));
    expect(list("Teams that may fit").getByRole("article", { name: TEAM })).toHaveTextContent("Engineering · another field");
    expect(card.getByText("Ben Sample, Cora Sample")).toBeInTheDocument();
    expect(card.getByText(/not institutionally approved research/)).toBeInTheDocument();
    expect(screen.getByText(/Picked by AI, which can be wrong/)).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("put teams that may have something first, and never say what a team lacks", async () => {
    const wants = makeMatch({ pairs: [THEY_NEED], proposal: { ...makeMatch().proposal, id: 41, title: "Crop water use" } });
    await open(found({ matches: [wants, makeMatch()] }));
    const cards = list("Teams that may fit").getAllByRole("article");
    expect(cards[0]).toHaveAccessibleName(TEAM);
    expect(cards[1]).toHaveTextContent("Wants your offerRainfall records");
    expect(cards[1]).not.toHaveTextContent(/missing|lack|they need|partly/i);
  });

  it("list a team that fits both ways once", async () => {
    await open(found({ matches: [makeMatch({ pairs: [THEY_NEED, THEY_OFFER] })] }));
    const cards = list("Teams that may fit").getAllByRole("article");
    expect(cards).toHaveLength(1);
    expect(cards[0]).toHaveTextContent("Wants your offerRainfall records");
  });

  it("say a paper could be built on or is related, never that you continue it", async () => {
    const related = makePaper({ label: "related", paper: { id: 71, title: "River maps", authors: [], year: null } });
    await open(found({ papers: [makePaper(), related] }));
    const papers = list("Published papers");
    expect(within(papers.getByRole("article", { name: "Short-range flood nowcasting" })).getByText("Could build on:")).toBeInTheDocument();
    expect(within(papers.getByRole("article", { name: "River maps" })).getByText("Related:")).toBeInTheDocument();
    expect(papers.queryByText(/continue/i)).not.toBeInTheDocument();
  });

  it("say what to do when nothing fits, and keep the plan", async () => {
    await open(found({ matches: [], papers: [] }));
    expect(screen.getByText(/No open proposal fits yet/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Edit your proposal" })).toBeInTheDocument();
    expect(screen.getByText("No paper in IRIS was close enough to show.")).toBeInTheDocument();
    expect(sidebar().getByRole("button", { name: "Need Observed water levels" })).toBeInTheDocument();
  });

  it("keep what was found when a search stopped before the papers", async () => {
    await open(found({ state: "failed", reason: "busy", papers: null }));
    expect(screen.getByText(/What was found before it stopped is still here\./)).toBeInTheDocument();
    expect(list("Teams that may fit").getByRole("article", { name: TEAM })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Published papers" })).not.toBeInTheDocument();
  });

  it("leave out a part of the wrong shape and keep the rest", async () => {
    await open(found({ matches: { oops: 1 } as never }));
    expect(screen.queryByRole("heading", { name: "Teams that may fit" })).not.toBeInTheDocument();
    expect(screen.getByRole("list", { name: "Published papers" })).toBeInTheDocument();
  });
});

describe("Your plan", () => {
  it("shows needs while teams are still being looked for, without counting teams", async () => {
    await open({ state: "matching", gaps: [GAP], offers: [OFFER] });
    expect(sidebar().getByRole("button", { name: "Need Observed water levels" })).toBeInTheDocument();
    expect(sidebar().queryByText(/team/)).not.toBeInTheDocument();
  });

  it("names what has no team yet first, and folds the rest with its sentence and teams", async () => {
    await open(found({ gaps: [{ ...GAP, id: 2, importance: "helpful", text: "a drone", quote: "We need a drone." }, GAP] }));
    const missing = within(sidebar().getByRole("list", { name: "No team yet" })).getAllByRole("listitem");
    expect(missing.map((row) => row.querySelector("p")?.textContent)).toEqual(["Drone1", "Rainfall records2"]);
    expect(sidebar().queryByRole("button", { name: "Need Observed water levels" })).not.toBeInTheDocument();
    await userEvent.click(sidebar().getByRole("button", { name: "With a possible team", expanded: false }));
    const met = within(sidebar().getByRole("list", { name: "With a possible team" }));
    expect(met.getAllByRole("listitem")[0]).toHaveTextContent(/^NeedObserved water levels3Key · 1 team/);
    await userEvent.click(met.getByRole("button", { name: "Need Observed water levels", expanded: false }));
    expect(met.getByText(GAP.plain)).toBeVisible();
    expect(met.getByRole("blockquote")).toHaveTextContent(GAP.quote);
    expect(met.getByRole("link", { name: TEAM })).toHaveAttribute("href", "/unilink/one?team=40");
  });

  it("puts the needs the plan depends on first, and opens the rest when everything has a team", async () => {
    const { unmount } = await open(found({ matches: [], gaps: [{ ...GAP, id: 2, importance: "helpful", text: "a drone" }, GAP] }));
    expect(within(sidebar().getByRole("list", { name: "No team yet" })).getAllByRole("listitem")[0]).toHaveTextContent(/^NeedObserved water levels1Key/);
    unmount();
    await open(found({ matches: [makeMatch({ pairs: [THEY_OFFER, THEY_NEED] })] }));
    expect(sidebar().getByRole("button", { name: "With a possible team", expanded: true })).toBeInTheDocument();
    expect(sidebar().queryByRole("list", { name: "No team yet" })).not.toBeInTheDocument();
  });

  it.each(["failed", "matching"] as const)("never says what has no team while a search is %s", async (state) => {
    await open(found({ state, reason: state === "failed" ? "busy" : "", papers: null }));
    const rows = within(sidebar().getByRole("list", { name: "Your needs and offers" })).getAllByRole("listitem");
    expect(rows[0]).toHaveTextContent(/^NeedObserved water levels1Key · 1 team/);
    expect(rows).toHaveLength(2);
    expect(sidebar().queryByText(/No team yet|possible team/)).not.toBeInTheDocument();
  });

  it("says so when there is no clear need", async () => {
    await open(found({ gaps: [], offers: [], matches: [], papers: [] }));
    expect(sidebar().getByText(/Nothing clear yet/)).toBeInTheDocument();
  });

  it("closes to a button, and opens again", async () => {
    await open(found());
    await userEvent.click(screen.getByRole("button", { name: "Close the sidebar" }));
    expect(screen.queryByRole("complementary")).not.toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole("button", { name: "Your plan" })).toHaveFocus());
    await userEvent.click(screen.getByRole("button", { name: "Your plan" }));
    expect(sidebar().getByText("AI can be wrong. Check the sources.")).toBeInTheDocument();
  });
});

describe("a team's page", () => {
  it("shows only their own words, and keeps what the AI says to the sidebar", async () => {
    const { container } = await open(found({ matches: [makeMatch({ pairs: [THEY_OFFER, THEY_OFFER, THEY_NEED] })] }));
    await userEvent.click(screen.getByRole("link", { name: TEAM }));
    expect(title()).toHaveAccessibleName(TEAM);
    expect(title()).toHaveFocus();
    expect(screen.getByRole("region", { name: "Abstract" })).toHaveTextContent("A study of bridges in flood season.");
    expect(screen.getByRole("navigation", { name: "Results" })).toHaveTextContent("1 of 2");
    const fit = within(sidebar("How you fit").getByRole("list", { name: "Matched on" }));
    const [have, want] = fit.getAllByRole("listitem").map((one) => within(one));
    expect(fit.getAllByRole("listitem")).toHaveLength(2);
    expect(fit.getAllByRole("listitem")[0]).toHaveTextContent(/^Partly fits your needObserved water levels/);
    expect(have.getByRole("button", { name: "Partly fits your need Observed water levels", expanded: true })).toBeInTheDocument();
    expect(have.getByText(/Only six bridges are covered/)).toHaveTextContent("Verify:");
    expect(have.getByText(THEY_OFFER.reason)).toBeVisible();
    expect(have.getAllByRole("figure").map((one) => one.textContent)).toEqual([`Their proposal1${THEY_OFFER.their_quote}`, `Your proposal2${THEY_OFFER.your_quote}`]);
    await userEvent.click(want.getByRole("button", { name: "Wants your offer Rainfall records" }));
    expect(want.getAllByRole("blockquote")).toHaveLength(2);
    expect(want.queryByText(/missing|lack/i)).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("has its own address, and Back returns to the card it was opened from", async () => {
    const { router } = await open(found());
    await userEvent.click(screen.getByRole("link", { name: TEAM }));
    expect(router.state.location.search).toBe("?team=40");
    await userEvent.click(screen.getByRole("link", { name: "Next result" }));
    expect(title()).toHaveAccessibleName("Short-range flood nowcasting");
    await router.navigate(-1);
    await waitFor(() => expect(title()).toHaveAccessibleName("Flood warnings"));
    expect(screen.getByRole("link", { name: "Short-range flood nowcasting" })).toHaveFocus();
  });

  it("opens straight from its address", async () => {
    await open(found(), "/unilink/one?team=40");
    expect(title()).toHaveAccessibleName(TEAM);
  });

  it("leads to your proposal when that team isn't there any more", async () => {
    const { router } = await open(found(), "/unilink/one?team=999");
    expect(title()).toHaveAccessibleName("Flood warnings");
    expect(router.state.location.search).toBe("");
  });

  it("writes a first message in their own words, which IRIS doesn't send", async () => {
    await open(found({ matches: [makeMatch({ pairs: [THEY_OFFER, THEY_NEED] })] }), "/unilink/one?team=40");
    await userEvent.click(screen.getByRole("button", { name: "Draft a message" }));
    const dialog = within(screen.getByRole("dialog", { name: "Draft a message" }));
    expect(dialog.getByText(/IRIS doesn't send this.*Ben Sample and Cora Sample/)).toBeInTheDocument();
    const message = dialog.getByRole<HTMLTextAreaElement>("textbox", { name: "Your message" });
    expect(message.value).toContain(`This part stood out: "${THEY_OFFER.their_quote}"`);
    expect(message.value).toContain("are looking for observed water levels");
    expect(message.value).toContain("We have rainfall records");
    const write = vi.fn(() => Promise.resolve());
    Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: write } });
    await userEvent.click(dialog.getByRole("button", { name: "Copy message" }));
    expect(write).toHaveBeenCalledExactlyOnceWith(message.value);
    expect(await dialog.findByText("Copied.")).toBeInTheDocument();
  });
});

describe("a paper's page", () => {
  it("says why, shows both sentences, and opens the paper", async () => {
    await open(found(), "/unilink/one?paper=70");
    const why = sidebar("Why this paper");
    expect(why.getByText("It leaves day-ahead forecasts open.")).toBeInTheDocument();
    expect(why.getAllByRole("blockquote")).toHaveLength(2);
    expect(why.getByRole("link", { name: "Open the paper" })).toHaveAttribute("href", "/records/70");
  });
});

describe("a number", () => {
  it("goes to the sentence, and Escape returns to the number", async () => {
    await open(found({ matches: [] }));
    const number = sidebar().getAllByRole("button", { name: `Source 1, your proposal: ${GAP.quote}` })[0];
    await userEvent.click(number);
    expect(marked()).toHaveTextContent(GAP.quote);
    expect(marked()).toHaveFocus();
    await userEvent.keyboard("{Escape}");
    await waitFor(() => expect(marked()).toBeNull());
    expect(number).toHaveFocus();
  });

  it("turns the page to your proposal from a team's, and Back leads to the team again", async () => {
    await open(found({ matches: [withTheirWords] }), "/unilink/one?team=40");
    const fit = sidebar("How you fit");
    await userEvent.click(fit.getAllByRole("button", { name: /^Source 1, their proposal/ })[0]);
    expect(title()).toHaveAccessibleName(TEAM);
    expect(marked()).toHaveTextContent(THEY_OFFER.their_quote);
    await userEvent.click(fit.getAllByRole("button", { name: /^Source 2, your proposal/ })[0]);
    expect(title()).toHaveAccessibleName("Flood warnings");
    expect(marked()).toHaveTextContent(THEY_OFFER.your_quote);
    expect(sidebar("How you fit")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: `Back to ${TEAM}` }));
    await waitFor(() => expect(title()).toHaveAccessibleName(TEAM));
    expect(marked()).toBeNull();
  });

  it("finds a sentence that a line break cuts, and one in what you have", async () => {
    await open(found({ text: IDEA.replace("validate the", "validate\nthe"), matches: [] }));
    await userEvent.click(sidebar().getAllByRole("button", { name: /^Source 1/ })[0]);
    expect(within(screen.getByRole("region", { name: "Abstract" })).getByText(/validate\s+the forecast/)).toBe(marked());
    await userEvent.click(sidebar().getAllByRole("button", { name: /^Source 2/ })[0]);
    expect(screen.getByRole("group", { name: "You can offer" })).toContainElement(marked());
  });

  it("shows the words themselves when they aren't in the text on the page", async () => {
    await open(found(), "/unilink/one?team=40");
    await userEvent.click(sidebar("How you fit").getAllByRole("button", { name: /^Source 1, their proposal/ })[0]);
    expect(screen.getByText(/The cited words, from outside the text above/)).toBeInTheDocument();
    expect(marked()).toHaveTextContent(THEY_OFFER.their_quote);
  });
});

describe("More to consider", () => {
  const ideas = () => within(sidebar().getByRole("list", { name: /More to consider/ })).getAllByRole("listitem");

  it("is apart, says these are looser, and names what backs each", async () => {
    await open(found({ more: [
      makeIdea({ id: 1, found_by: "similar", seen_in: [{ id: 1, title: "River maps" }, { id: 2, title: "Dam study" }] }),
      makeIdea({ id: 2, found_by: "similar" }), makeIdea({ id: 3 }), makeIdea({ id: 4, quote: "We need a drone." }),
      makeIdea({ id: 5, kind: "offer", text: "a trained model", question: "", quote: "" }),
    ] }));
    await userEvent.click(sidebar().getByRole("button", { name: "More to consider (5)" }));
    expect(sidebar().getByText("Looser ideas that may not apply. No team was found from them.")).toBeInTheDocument();
    const asked = "Who will look after it once the project ends?";
    expect(ideas().map((one) => one.textContent)).toEqual([
      `${asked}Seen in River maps; Dam study`, `${asked}Similar projects usually need this`, `${asked}Common to most projects`,
      `${asked}Guessed from your text3`, "Could you offer a trained model?Common to most projects",
    ]);
  });

  it("isn't drawn when there is nothing to put in it", async () => {
    await open(found());
    expect(sidebar().queryByText(/More to consider/)).not.toBeInTheDocument();
  });

  it("adds the chosen ideas to what you typed", async () => {
    const more: Consideration[] = [makeIdea({ id: 1 }), makeIdea({ id: 2, text: "a boat" }), makeIdea({ id: 3, kind: "offer", text: "a trained model" })];
    const { router } = await open(found({ more }));
    await userEvent.click(sidebar().getByRole("button", { name: "More to consider (3)" }));
    const add = sidebar().getByRole("button", { name: "Add to your proposal" });
    expect(add).toBeDisabled();
    for (const box of sidebar().getAllByRole("checkbox")) await userEvent.click(box);
    await userEvent.click(add);
    expect(router.state.location.pathname).toBe("/unilink");
    expect(router.state.location.state).toMatchObject({
      draft: { text: IDEA, need: "We need a drone. We also need upkeep and a boat.", have: `${OFFER.quote} We also have a trained model.` },
    });
  });

  it("only lists them for a proposal in IRIS, which has no such fields", async () => {
    await open(found({ kind: "proposal", title: "", text: "", proposal: OWN, more: [makeIdea()] }));
    await userEvent.click(sidebar().getByRole("button", { name: "More to consider (1)" }));
    expect(sidebar().queryByRole("checkbox")).not.toBeInTheDocument();
  });
});

describe("your own text", () => {
  it("is folded under one line, and a number opens it at the sentence", async () => {
    await open(found({ matches: [] }));
    const fold = () => screen.queryByRole("button", { name: "Your abstract and details" });
    expect(fold()).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByRole("region", { name: "Abstract" })).not.toBeInTheDocument();
    await userEvent.click(sidebar().getAllByRole("button", { name: /^Source 1/ })[0]);
    expect(screen.getByRole("region", { name: "Abstract" })).toContainElement(marked());
    await userEvent.keyboard("{Escape}");
    await waitFor(() => expect(fold()).toHaveAttribute("aria-expanded", "false"));
    await userEvent.click(fold()!);
    expect(screen.getByRole("region", { name: "Abstract" })).toHaveTextContent(IDEA);
    await userEvent.click(fold()!);
    expect(screen.queryByRole("region", { name: "Abstract" })).not.toBeInTheDocument();
  });

  it.each([
    ["the line that opens it", () => screen.getByRole("button", { name: "Your abstract and details" })],
    ["the button beside the sentence", () => screen.getByRole("button", { name: "Back to results" })],
    ["the same number", () => sidebar().getAllByRole("button", { name: /^Source 1/ })[0]],
  ])("folds again after a citation, from %s", async (_name, control) => {
    await open(found({ matches: [] }));
    await userEvent.click(sidebar().getAllByRole("button", { name: /^Source 1/ })[0]);
    await userEvent.click(control());
    await waitFor(() => expect(marked()).toBeNull());
    expect(screen.queryByRole("region", { name: "Abstract" })).not.toBeInTheDocument();
  });
});

describe("where there is no room beside the page", () => {
  beforeEach(() => {
    vi.stubGlobal("matchMedia", (query: string) => ({ matches: true, media: query, addEventListener: vi.fn(), removeEventListener: vi.fn() }));
  });

  it("starts closed, opens over the page, and tucks away while a sentence is read", async () => {
    const { container } = await open(found({ matches: [] }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Your plan" }));
    const over = within(screen.getByRole("dialog", { name: "Your plan" }));
    await expectNoBlockingA11yViolations(container);
    await userEvent.click(over.getAllByRole("button", { name: /^Source 1/ })[0]);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(marked()).toHaveFocus();
    await userEvent.click(screen.getByRole("button", { name: "Your plan: back to the summary" }));
    expect(await screen.findByRole("dialog", { name: "Your plan" })).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Your plan" })).toHaveFocus();
  });

  it("puts a team's summary in the page, and returns from a sentence to its number", async () => {
    const { container } = await open(found({ matches: [withTheirWords] }), "/unilink/one?team=40");
    const fit = () => within(screen.getByRole("region", { name: "How you fit" }));
    expect(screen.queryByRole("complementary")).not.toBeInTheDocument();
    expect(fit().getAllByRole("blockquote")).toHaveLength(2);
    expect(fit().getByText("AI can be wrong. Check the sources.")).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
    await userEvent.click(fit().getByRole("button", { name: /^Source 2, your proposal/ }));
    expect(title()).toHaveAccessibleName("Flood warnings");
    expect(marked()).toHaveFocus();
    await userEvent.click(screen.getByRole("button", { name: "How you fit: back to the summary" }));
    await waitFor(() => expect(title()).toHaveAccessibleName(TEAM));
    expect(fit().getByRole("button", { name: /^Source 2, your proposal/ })).toHaveFocus();
  });
});
