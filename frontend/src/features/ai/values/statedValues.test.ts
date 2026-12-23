import { describe, expect, it } from "vitest";
import { readStated, withUnit } from "./statedValues";

const fact = { kind: "stated_values", row_name: "System", columns: ["Speedup"], unit: "×", chart_only: false,
  rows: [{ label: "A", values: ["1.30"], citations: [1] }, { label: "B", values: ["2"], citations: [1, 2] }] };
const row = (over: object) => ({ ...fact, rows: [{ ...fact.rows[0], ...over }, fact.rows[1]] });

describe("the checked tables a page can draw", () => {
  it("reads a table, and nothing the page was not promised", () => {
    const kept = Object.fromEntries(Object.entries(fact).filter(([key]) => key !== "kind"));
    expect(readStated([{ kind: "exact_count" }, { ...fact, secret: 1 }])).toEqual([kept]);
  });

  it.each([
    ["no facts", undefined], ["another kind", [{ ...fact, kind: "other" }]],
    ["too many columns", [{ ...fact, columns: ["a", "b", "c", "d"] }]], ["one row", [{ ...fact, rows: [fact.rows[0]] }]],
    ["a missing value", [row({ values: [] })]], ["a value that is no number", [row({ values: ["1.3x"] })]],
    ["a number instead of its printed form", [row({ values: [1.3] })]], ["positions on some rows only", [row({ at: "1" })]],
    ["a row without a name", [row({ label: " " })]], ["a unit that is no text", [{ ...fact, unit: 3 }]],
  ])("skips %s", (_name, facts) => { expect(readStated(facts)).toEqual([]); });

  it("writes a unit as print does", () => {
    expect([withUnit("3.30", "×"), withUnit("12", "ms"), withUnit("12", "ms", true), withUnit("85", "%", true), withUnit("7", null)])
      .toEqual(["3.30×", "12 ms", "12", "85%", "7"]);
  });
});
