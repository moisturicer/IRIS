/** Figures reach a stored answer in Ask IRIS and Paper Chat, from Django's listing (IR-293). */
import { MemoryRouter } from "react-router-dom";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { apiClient } from "@/api/client";
import { RuntimeReader } from "./RuntimeReader";

const CAPTION = "Figure 5. Accuracy by training size.";
const run = { protocol: "runs-reader-1", id: "run-1", conversation_id: "c", question: "How accurate?", state: "completed",
  version: 1, depth: "ordinary", awaiting_reader: false, plan: null, context: null, capabilities: { manual_compaction: false } };
const conversation = { protocol: "runs-reader-1", id: "c", revision: 1, runs: [run], turns: [{
  id: "t", run_id: "run-1", ordinal: 1, question: "How accurate?", answer: "Accuracy rises with more data [1].",
  citations: [{ record_id: 7, page: 4, quote: CAPTION, regions: [] }], papers: [],
}] };

function serve(figures: () => Promise<unknown>) {
  return vi.spyOn(apiClient, "get").mockImplementation(async (path) => {
    const url = String(path);
    if (url === "/records/7/figures/") return { data: await figures() };
    if (url === "/records/7/figures/50/") return { data: new Blob(["png"]) };
    if (url === "/records/7/") return { data: { title: "Flood Prediction", authors: [] } };
    return { data: url.includes("conversations") ? conversation : run };
  });
}

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => "blob:figure");
  URL.revokeObjectURL = vi.fn();
});
afterEach(() => vi.restoreAllMocks());

test.each([["Ask IRIS", undefined], ["Paper Chat", 7]])("%s shows the figure a stored answer cites", async (_name, recordId) => {
  const get = serve(async () => [{ id: 50, page: 4, caption: CAPTION }]);
  render(<MemoryRouter><RuntimeReader conversationId="c" recordId={recordId} /></MemoryRouter>);

  expect(await screen.findByRole("figure", { name: CAPTION })).toBeInTheDocument();
  expect(get.mock.calls.filter(([path]) => path === "/records/7/figures/")).toHaveLength(1);
});

test("an answer whose paper's figures are refused reads as it did", async () => {
  const get = serve(() => Promise.reject(new Error("404")));
  render(<MemoryRouter><RuntimeReader conversationId="c" /></MemoryRouter>);

  expect(await screen.findByText(/Accuracy rises with more data/)).toBeInTheDocument();
  await waitFor(() => expect(get).toHaveBeenCalledWith("/records/7/figures/"));
  expect(screen.queryByRole("figure")).toBeNull();
  expect(screen.queryByRole("alert")).toBeNull();
});
