/** A checked table reaches the reader as a chart in a saved answer (IR-1450). */
import { MemoryRouter } from "react-router-dom";
import { render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { apiClient } from "@/api/client";
import { RuntimeReader } from "./RuntimeReader";

const run = { protocol: "runs-reader-1", id: "run-1", conversation_id: "c", question: "Chart the speedups", state: "completed",
  version: 1, depth: "ordinary", awaiting_reader: false, plan: null, context: null, capabilities: { manual_compaction: false } };
const citation = { record_id: 57, page: 9, quote: "1.31× and 1.56×", regions: [] };
const TABLE = "| Compared with | Speedup |\n|---|---|\n| FA-CLI [1] | 1.31× |\n| Orca [1] | 1.56× |\n| H3 [1] | 3.30× |";
const fact = { kind: "stated_values", row_name: "Compared with", columns: ["Speedup"], unit: "×", chart_only: false,
  rows: [["FA-CLI", "1.31"], ["Orca", "1.56"], ["H3", "3.30"]].map(([label, value]) => ({ label, values: [value], citations: [1] })) };

function open(answer: string, facts: unknown, citations: unknown[] = [citation]) {
  const conversation = { protocol: "runs-reader-1", id: "c", revision: 1, runs: [run], turns: [{ id: "t", run_id: "run-1", ordinal: 1,
    question: run.question, answer, citations, papers: [], created_at: "2026-12-23T03:00:00Z", facts }] };
  vi.spyOn(apiClient, "get").mockImplementation(async (path) => ({ data: String(path).includes("conversations") ? conversation : run }));
  render(<MemoryRouter><RuntimeReader conversationId="c" /></MemoryRouter>);
}
afterEach(() => vi.restoreAllMocks());

test("the chart comes under its table, with the table's own citation", async () => {
  open(`HBFlex is faster [1].\n\n${TABLE}`, [fact]);
  const chart = await screen.findByRole("figure", { name: "Speedup" });
  expect(screen.getByRole("table")).toBeInTheDocument();
  expect(within(chart).getByRole("link")).toHaveAttribute("href", expect.stringContaining("/records/57"));
});

test("a reader who asked for only the chart gets no table beside it", async () => {
  open(TABLE, [{ ...fact, chart_only: true }]);
  expect(await screen.findByRole("figure", { name: "Speedup" })).toBeInTheDocument();
  expect(screen.queryByRole("table")).toBeNull();
});

test.each([["no stored values", []], ["an older server", undefined], ["values it cannot read", [{ ...fact, rows: "?" }]]])(
  "with %s the table stands alone", async (_name, facts) => {
    open(TABLE, facts);
    // The table is drawn again once the paper's figures are known.
    await waitFor(() => expect(screen.getByRole("table")).toBeInTheDocument());
    expect(screen.queryByRole("figure")).toBeNull();
  });

test("a withheld answer has no chart", async () => {
  open("The answer is no longer available.", [], []);
  expect(await screen.findByText("The answer is no longer available.")).toBeInTheDocument();
  expect(screen.queryByRole("figure")).toBeNull();
});
