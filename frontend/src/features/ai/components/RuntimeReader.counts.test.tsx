/** A stored exact count reaches the reader as a chart under the answer (IR-1441). */
import { MemoryRouter } from "react-router-dom";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";
import { apiClient } from "@/api/client";
import { RuntimeReader } from "./RuntimeReader";

const run = { protocol: "runs-reader-1", id: "run-1", conversation_id: "c", question: "How many a year?", state: "completed",
  version: 1, depth: "ordinary", awaiting_reader: false, plan: null, context: null, capabilities: { manual_compaction: false } };
const fact = { kind: "exact_count", total: 6, filters: { classification: "Hydrology" }, group_by: "year",
  groups: [{ value: 2024, count: 2 }, { value: 2025, count: 4 }], ungrouped: 0, scope: "readable_records", relative_to: "" };

function open(answer: string, facts: unknown) {
  const conversation = { protocol: "runs-reader-1", id: "c", revision: 1, runs: [run], turns: [{ id: "t", run_id: "run-1", ordinal: 1,
    question: run.question, answer, citations: [], papers: [], created_at: "2026-12-22T03:00:00Z", facts }] };
  const post = vi.spyOn(apiClient, "post");
  vi.spyOn(apiClient, "get").mockImplementation(async (path) => ({ data: String(path).includes("conversations") ? conversation : run }));
  render(<MemoryRouter><RuntimeReader conversationId="c" /></MemoryRouter>);
  return post;
}
afterEach(() => vi.restoreAllMocks());

test("a group's question waits in the message box, and never replaces the reader's words", async () => {
  const post = open("There were 2 in 2024 and 4 in 2025.", [fact]);
  const chart = await screen.findByRole("figure", { name: "Papers by completion year" });
  await userEvent.click(within(chart).getByRole("button", { name: "Table" }));
  const box = screen.getByRole("textbox", { name: "Ask about the research in IRIS" });
  const sent = post.mock.calls.length;

  await userEvent.click(within(chart).getByRole("button", { name: "Ask about 2025" }));
  expect(box).toHaveValue("Which papers are in the Area “Hydrology” and were completed in 2025?");
  await userEvent.click(within(chart).getByRole("button", { name: "Ask about 2024" }));
  expect(box).toHaveValue("Which papers are in the Area “Hydrology” and were completed in 2024?");

  await userEvent.type(box, " And why");
  await userEvent.click(within(chart).getByRole("button", { name: "Ask about 2025" }));
  expect(box).toHaveValue("Which papers are in the Area “Hydrology” and were completed in 2024? And why");
  expect(post.mock.calls).toHaveLength(sent);
});

test.each([
  ["a withheld answer", "The answer is no longer available.", []],
  ["an answer about one group", "There were 4 in 2025.", [fact]],
  ["an older server", "There were 2 in 2024 and 4 in 2025.", undefined],
])("%s has no chart", async (_name, answer, facts) => {
  open(answer, facts);
  expect(await screen.findByText(answer)).toBeInTheDocument();
  expect(screen.queryByRole("figure")).toBeNull();
});
