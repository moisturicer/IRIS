import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi, expect, test, afterEach, beforeEach } from "vitest";
import { apiClient } from "@/api/client";
import { RuntimeReader } from "./RuntimeReader";

const scrolled = vi.fn();
beforeEach(() => {
  scrolled.mockReset();
  // jsdom has no layout, so record which element was brought into view.
  Element.prototype.scrollIntoView = function (this: Element) { scrolled(this.textContent ?? ""); };
});
afterEach(() => { vi.restoreAllMocks(); });

const run = (id: string, state: string) => ({ protocol: "runs-reader-1", id, conversation_id: "c", question: `${id}?`,
  state, version: 1, depth: "ordinary", awaiting_reader: false, sources_available: true, plan: null, context: null,
  capabilities: { manual_compaction: false } });
const turn = (id: string, ordinal: number) => ({ id: `t-${id}`, run_id: id, ordinal, question: `${id}?`,
  answer: `Answer to ${id}.`, kind: "answer", citations: [] });
const lastScrolled = () => scrolled.mock.calls[scrolled.mock.calls.length - 1]?.[0] as string | undefined;

test("opening a conversation scrolls to the start of its latest answer (IR-1391)", async () => {
  vi.spyOn(apiClient, "get").mockResolvedValue({ data: { protocol: "runs-reader-1", id: "c", revision: 2,
    runs: [run("ask-1", "completed"), run("ask-2", "completed")], turns: [turn("ask-1", 1), turn("ask-2", 2)] } });
  render(<MemoryRouter><RuntimeReader conversationId="c" /></MemoryRouter>);
  await screen.findByText("Answer to ask-2.");
  await waitFor(() => expect(lastScrolled()).toContain("Answer to ask-2."));
  expect(lastScrolled()).not.toContain("Answer to ask-1.");
});

test("a follow-up's answer is brought into view when it lands (IR-1391)", async () => {
  const state = { served: { protocol: "runs-reader-1", id: "c", revision: 1, runs: [run("ask-1", "completed")],
    turns: [turn("ask-1", 1)] } as Record<string, unknown>, polled: 0 };
  vi.spyOn(apiClient, "get").mockImplementation(async (path) => {
    if (String(path).includes("conversations")) return { data: state.served };
    state.polled += 1;
    state.served = { protocol: "runs-reader-1", id: "c", revision: 2,
      runs: [run("ask-1", "completed"), run("ask-2", "completed")], turns: [turn("ask-1", 1), turn("ask-2", 2)] };
    return { data: run("ask-2", "completed") };
  });
  vi.spyOn(apiClient, "post").mockImplementation(async () => {
    state.served = { ...state.served, runs: [run("ask-1", "completed"), run("ask-2", "running")] };
    return { data: run("ask-2", "running") };
  });
  const user = userEvent.setup();
  render(<MemoryRouter><RuntimeReader conversationId="c" /></MemoryRouter>);
  await screen.findByText("Answer to ask-1.");
  await user.type(screen.getByRole("textbox"), "Give me a summary");
  await user.click(screen.getByRole("button", { name: "Send message" }));
  expect(await screen.findByText("Answer to ask-2.", {}, { timeout: 4000 })).toBeInTheDocument();
  await waitFor(() => expect(lastScrolled()).toContain("Answer to ask-2."));
});

test("figures arriving late do not push the start of a finished answer out of view (IR-293)", async () => {
  let grow = () => {};
  vi.stubGlobal("ResizeObserver", class {
    constructor(callback: () => void) { grow = callback; }
    observe() {} unobserve() {} disconnect() {}
  });
  vi.spyOn(apiClient, "get").mockResolvedValue({ data: { protocol: "runs-reader-1", id: "c", revision: 1,
    runs: [run("ask-1", "completed")], turns: [turn("ask-1", 1)] } });
  const { container } = render(<MemoryRouter><RuntimeReader conversationId="c" /></MemoryRouter>);
  const answer = (await screen.findByText("Answer to ask-1.")).closest(".scroll-mt-4")!;
  const box = container.querySelector<HTMLElement>(".overflow-y-auto")!;
  // The answer starts 100px down; figures have made the thread 2000px tall in a 500px window.
  Object.defineProperties(box, { scrollHeight: { value: 2000 }, clientHeight: { value: 500 } });
  answer.getBoundingClientRect = () => ({ top: 100 - box.scrollTop }) as DOMRect;
  box.scrollTop = 0;

  grow();

  expect(box.scrollTop).toBeGreaterThan(0);
  expect(box.scrollTop).toBeLessThanOrEqual(100);
  vi.unstubAllGlobals();
});
