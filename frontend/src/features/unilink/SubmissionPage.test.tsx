/** One submission: its progress, why it stopped, and what was sent (IR-1458, part 1). */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";

import { unilinkApi } from "@/api/unilink";
import type { Submission } from "@/types/unilink";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { render, screen, userEvent, waitFor } from "@/test/render";

import SubmissionPage from "./SubmissionPage";
import { IDEA, makeRow, makeSubmission, refused } from "./unilinkFixture";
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
  it("shows the step it is on and says the page can be left", async () => {
    api.get.mockResolvedValue(answer());
    const { container } = open();
    expect(await screen.findByRole("heading", { level: 1, name: "Flood warnings" })).toBeInTheDocument();
    expect(screen.getByRole("listitem", { current: "step" })).toHaveTextContent("Reading it and looking for gaps");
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
    expect(screen.getByRole("listitem", { current: "step" })).toHaveTextContent("Waiting to start");
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(screen.getByRole("listitem", { current: "step" })).toHaveTextContent("Waiting to start");
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(screen.getByRole("listitem", { current: "step" })).toHaveTextContent("Looking for teams and papers");
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(screen.queryByRole("heading", { name: "Searching" })).not.toBeInTheDocument();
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
    expect(await screen.findByRole("heading", { name: "Searching" })).toBeInTheDocument();
  });

  it("offers editing, not the same search, for a text that is too long to read", async () => {
    api.get.mockResolvedValue(answer({ state: "failed", reason: "too_long" }));
    const { router } = open();
    await userEvent.click(await screen.findByRole("button", { name: "Edit your text" }));
    expect(router.state.location.state).toEqual({ draft: { title: "Flood warnings", text: IDEA } });
  });

  it("offers no pointless repeat of a text that is too long", async () => {
    api.get.mockResolvedValue(answer({ state: "failed", reason: "too_long" }));
    open();
    await screen.findByRole("button", { name: "Edit your text" });
    expect(screen.queryByRole("button", { name: "Search again" })).not.toBeInTheDocument();
  });

  it.each([
    ["out_of_date", "The proposal changed after this search"],
    ["no_longer_allowed", "UniLink can't read this proposal any more"],
    ["spending_refused", "UniLink has reached its spending limit"],
    ["a_new_code", "Something went wrong in IRIS"],
  ])("explains %s for a proposal", async (reason, title) => {
    api.get.mockResolvedValue(answer({
      state: "failed", reason, kind: "proposal", title: "", text: "", proposal: { id: 12, title: "Floods on small rivers" },
    }));
    open();
    expect(await screen.findByRole("heading", { name: title })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Edit your text" })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Floods on small rivers" })).toHaveAttribute("href", "/records/12");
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
  expect(await screen.findByRole("alert")).toHaveTextContent("Your submission didn't load");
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
