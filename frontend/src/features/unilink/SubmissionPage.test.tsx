/** One proposal's page: its search, why it stopped, and what was sent (IR-1458, IR-1469). */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";

import { unilinkApi } from "@/api/unilink";
import type { Submission } from "@/types/unilink";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { render, screen, userEvent, waitFor, within } from "@/test/render";

import SubmissionPage from "./SubmissionPage";
import { IDEA, makeRow, makeSubmission, OWN, refused } from "./unilinkFixture";
import { POLL_MS } from "./useSubmission";

vi.mock("@/api/unilink", () => ({ unilinkApi: { list: vi.fn(), get: vi.fn(), submit: vi.fn(), remove: vi.fn() } }));
const api = vi.mocked(unilinkApi);

const answer = (over: Partial<Submission> = {}) => ({ data: makeSubmission(over) }) as never;

function open() {
  const router = createMemoryRouter(
    [{ path: "/unilink", element: <h1>UniLink</h1> }, { path: "/unilink/:id", element: <SubmissionPage /> }],
    { initialEntries: ["/unilink/one"] });
  return { router, ...render(<RouterProvider router={router} />) };
}

beforeEach(() => { vi.resetAllMocks(); });
afterEach(() => { vi.useRealTimers(); });

describe("a running search", () => {
  it("says what it is doing, and that the page can be left", async () => {
    api.get.mockResolvedValue(answer());
    const { container } = open();
    expect(await screen.findByRole("heading", { level: 1, name: "Flood warnings" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Reading your proposal");
    expect(within(screen.getByRole("list", { name: "Steps" })).getByText("Reading your proposal").closest("li")).toHaveAttribute("aria-current", "step");
    expect(screen.getByText(/You can leave this page/)).toBeInTheDocument();
    expect(screen.getByText(IDEA)).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("asks again until the search ends, through one missed answer", async () => {
    vi.useFakeTimers();
    api.get.mockResolvedValueOnce(answer({ state: "queued" }))
      .mockRejectedValueOnce(refused(500))
      .mockResolvedValueOnce(answer({ state: "matching" }))
      .mockResolvedValue(answer({ state: "done" }));
    open();
    await act(() => vi.advanceTimersByTimeAsync(0));
    expect(screen.getByRole("status")).toHaveTextContent("Waiting to start");
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(screen.getByRole("status")).toHaveTextContent("Waiting to start");
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(screen.getByRole("status")).toHaveTextContent("Finding teams");
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(screen.queryByText(/You can leave this page/)).not.toBeInTheDocument();
    const asked = api.get.mock.calls.length;
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS * 20));
    expect(api.get).toHaveBeenCalledTimes(asked);
  });

  it("becomes not available when it is deleted somewhere else", async () => {
    vi.useFakeTimers();
    api.get.mockResolvedValueOnce(answer()).mockRejectedValue(refused(404));
    open();
    await act(() => vi.advanceTimersByTimeAsync(0));
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(screen.getByRole("heading", { name: "Submission not available" })).toBeInTheDocument();
  });
});

describe("a search that stopped", () => {
  it("says the AI service didn't answer, and Search again sends the same text", async () => {
    api.get.mockImplementation(((id: string) =>
      Promise.resolve(id === "one" ? answer({ state: "failed", reason: "model_unavailable" }) : answer({ id }))) as never);
    api.submit.mockResolvedValue({ data: makeRow({ id: "two" }) } as never);
    const { router } = open();
    expect(await screen.findByRole("heading", { name: "The AI service didn't answer" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Search again" }));
    expect(api.submit).toHaveBeenCalledExactlyOnceWith({ title: "Flood warnings", text: IDEA });
    await waitFor(() => expect(router.state.location.pathname).toBe("/unilink/two"));
    expect(await screen.findByText(/You can leave this page/)).toBeInTheDocument();
  });

  it("offers editing, not the same search, for a text that is too long to read", async () => {
    api.get.mockResolvedValue(answer({ state: "failed", reason: "too_long", need: "We need water levels." }));
    const { router } = open();
    await userEvent.click(await screen.findByRole("button", { name: "Edit your proposal" }));
    expect(router.state.location.state).toMatchObject({ draft: { title: "Flood warnings", text: IDEA, need: "We need water levels." } });
  });

  it("offers no pointless repeat of a text that is too long", async () => {
    api.get.mockResolvedValue(answer({ state: "failed", reason: "too_long" }));
    open();
    await screen.findByRole("button", { name: "Edit your proposal" });
    expect(screen.queryByRole("button", { name: "Search again" })).not.toBeInTheDocument();
  });

  it.each([
    ["out_of_date", "The proposal changed after this search"],
    ["no_longer_allowed", "UniLink can't read this proposal any more"],
    ["spending_refused", "UniLink has reached its spending limit"],
    ["a_new_code", "Something went wrong in IRIS"],
  ])("explains %s for a proposal", async (reason, title) => {
    api.get.mockResolvedValue(answer({
      state: "failed", reason, kind: "proposal", title: "", text: "", proposal: OWN,
    }));
    open();
    expect(await screen.findByRole("heading", { name: title })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Edit your proposal" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Edit" })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open in IRIS" })).toHaveAttribute("href", "/records/12");
  });
});

it("shows the same screen for someone else's submission as for a missing one", async () => {
  api.get.mockRejectedValue(refused(404));
  open();
  expect(await screen.findByRole("heading", { name: "Submission not available" })).toBeInTheDocument();
});

it("offers another try when the answer has the wrong shape", async () => {
  api.get.mockResolvedValue({ data: { count: 0, results: [] } } as never);
  open();
  expect(await screen.findByRole("alert")).toHaveTextContent("Your proposal didn't load");
  expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
});

it("returns to the list after deleting", async () => {
  api.get.mockResolvedValue(answer({ state: "done" }));
  api.remove.mockResolvedValue({} as never);
  const { router } = open();
  await userEvent.click(await screen.findByRole("button", { name: "Delete" }));
  await userEvent.click(screen.getAllByRole("button", { name: "Delete" }).at(-1)!);
  await waitFor(() => expect(router.state.location.pathname).toBe("/unilink"));
});

describe("the proposal itself", () => {
  const people = () => screen.getAllByRole("list", { name: "People" })[0];

  it("shows everything that was typed, the names included", async () => {
    api.get.mockResolvedValue(answer({
      state: "done", keywords: "Floods, Sensors", have: "We have rain gauges.", proponents: "Mia Sample, Juan Sample", adviser: "Ana Sample",
    }));
    open();
    await screen.findByRole("heading", { level: 1, name: "Flood warnings" });
    await userEvent.click(screen.getByRole("button", { name: "Your abstract and details" }));
    expect(people()).toHaveTextContent(/Mia Sample.*Juan Sample.*Ana Sample · Adviser/);
    expect(screen.getByRole("list", { name: "Area and keywords" })).toHaveTextContent("FloodsSensors");
    const details = screen.getByRole("region", { name: "What you bring and look for" });
    expect(within(details).getByRole("group", { name: "You can offer" })).toHaveTextContent("We have rain gauges.");
    expect(within(details).queryByRole("group", { name: "You're looking for" })).not.toBeInTheDocument();
  });

  it("shows a proposal in IRIS with its own details", async () => {
    api.get.mockResolvedValue(answer({ state: "done", kind: "proposal", title: "", text: "", proposal: OWN }));
    open();
    await screen.findByRole("heading", { level: 1, name: OWN.title });
    expect(people()).toHaveTextContent(/Mia Sample.*Ana Sample · Adviser/);
    await userEvent.click(screen.getByRole("button", { name: "Your abstract and details" }));
    expect(screen.getByRole("region", { name: "Abstract" })).toHaveTextContent(IDEA);
    expect(screen.queryByRole("region", { name: "What you need" })).not.toBeInTheDocument();
  });
});
