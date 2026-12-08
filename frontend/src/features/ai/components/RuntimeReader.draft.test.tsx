import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { MemoryRouter } from "react-router-dom";
import { vi, expect, test, afterEach } from "vitest";
import { apiClient } from "@/api/client";
import { RuntimeReader } from "./RuntimeReader";

afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

const run = (id: string, state: string) => ({ protocol: "runs-reader-1", id, conversation_id: "c", question: `${id}?`,
  state, version: 1, depth: "ordinary", awaiting_reader: false, sources_available: true, plan: null, context: null,
  capabilities: { manual_compaction: false } });
const turn = (id: string) => ({ id: `t-${id}`, run_id: id, ordinal: 1, question: `${id}?`, answer: `Answer to ${id}.`,
  kind: "answer", citations: [] });

/** A draft stream that sends unchecked words, as a deployment publishing drafts would. */
function draftStream(words: string) {
  const fetch = vi.fn(async () => new Response(`data: ${JSON.stringify({ t: "text", d: words })}\n\n`,
    { status: 200, headers: { "Content-Type": "text/event-stream" } }));
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

test("unchecked draft text is never shown, and a follow-up shows the previous answer once (IR-1379)", async () => {
  const fetch = draftStream("Unchecked words");
  const state = { served: { protocol: "runs-reader-1", id: "c", revision: 1, runs: [run("ask-1", "completed")],
    turns: [turn("ask-1")] } };
  vi.spyOn(apiClient, "get").mockImplementation(async (path) => ({
    data: String(path).includes("conversations") ? state.served : run("ask-2", "running") }));
  vi.spyOn(apiClient, "post").mockImplementation(async () => {
    state.served = { ...state.served, runs: [run("ask-1", "completed"), run("ask-2", "running")] };
    return { data: run("ask-2", "running") };
  });
  const user = userEvent.setup();
  render(<MemoryRouter><RuntimeReader conversationId="c" /></MemoryRouter>);
  expect(await screen.findByText("Answer to ask-1.")).toBeInTheDocument();
  await user.type(screen.getByRole("textbox"), "Give me a summary");
  await user.click(screen.getByRole("button", { name: "Send message" }));
  expect(await screen.findByRole("heading", { name: "Researching…" })).toBeInTheDocument();
  await new Promise(resolve => setTimeout(resolve, 300));
  expect(screen.queryByText(/Unchecked words/)).not.toBeInTheDocument();
  expect(screen.getAllByText("Answer to ask-1.")).toHaveLength(1);
  expect(fetch).not.toHaveBeenCalledWith(expect.stringContaining("/draft"), expect.anything());
});

test("a new conversation's first answer appears when its run ends, without reopening it (IR-1379)", async () => {
  const state = { reopened: 0 };
  vi.spyOn(apiClient, "get").mockImplementation(async (path) => {
    if (!String(path).includes("conversations")) return { data: run("ask-1", "completed") };
    state.reopened += 1;
    return { data: state.reopened === 1
      ? { protocol: "runs-reader-1", id: "c", revision: 0, runs: [run("ask-1", "running")], turns: [] }
      : { protocol: "runs-reader-1", id: "c", revision: 1, runs: [run("ask-1", "completed")], turns: [turn("ask-1")] } };
  });
  vi.spyOn(apiClient, "post").mockResolvedValue({ data: run("ask-1", "running") });
  // The page moves to the conversation's address once the first question is sent.
  function Page() {
    const [id, setId] = useState<string>();
    return <RuntimeReader conversationId={id} onConversation={setId} />;
  }
  const user = userEvent.setup();
  render(<MemoryRouter><Page /></MemoryRouter>);
  await user.type(screen.getByRole("textbox"), "What does MeshKV propose?");
  await user.click(screen.getByRole("button", { name: "Send message" }));
  expect(await screen.findByText("Answer to ask-1.", {}, { timeout: 4000 })).toBeInTheDocument();
  await waitFor(() => expect(screen.queryByRole("heading", { name: "Researching…" })).not.toBeInTheDocument());
});
