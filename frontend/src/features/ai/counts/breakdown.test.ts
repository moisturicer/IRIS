import { describe, expect, it } from "vitest";
import { breakdown, readCounts, shareLabel, shownRows, type ExactCount } from "./breakdown";

const count = (over: Partial<ExactCount> = {}): ExactCount => ({
  total: 21, filters: {}, group_by: "year", ungrouped: 0,
  groups: [{ value: 2022, count: 4 }, { value: 2023, count: 2 }, { value: 2025, count: 15 }], ...over,
});
const fact = (over: object = {}) => ({ kind: "exact_count", scope: "readable_records", relative_to: "of the records you can see", ...count(), ...over });
const areas = (n: number) => Array.from({ length: n }, (_, i) => ({ value: `Area ${String.fromCharCode(65 + i)}`, count: i + 1 }));

describe("the counts a page can draw", () => {
  it("reads a grouped exact count and nothing else on the Turn", () => {
    expect(readCounts([{ kind: "keyword_sample", papers: 3 }, fact(), { kind: "reading_coverage", title: "T" }])).toEqual([count()]);
  });

  it.each([
    ["an ungrouped count", fact({ group_by: null, groups: [] })],
    ["a single group", fact({ groups: [{ value: 2025, count: 15 }] })],
    ["a grouping this page does not know", fact({ group_by: "adviser" })],
    ["a filter this page cannot describe", fact({ filters: { adviser: "A" } })],
    ["a count that is not a number", fact({ groups: [{ value: 2022, count: "4" }, { value: 2023, count: 2 }] })],
    ["a year that is not a number", fact({ groups: [{ value: "x", count: 4 }, { value: "y", count: 2 }] })],
  ])("skips %s", (_name, skipped) => expect(readCounts([skipped])).toEqual([]));

  it.each([undefined, null, "facts", {}])("reads %s as none", (facts) => expect(readCounts(facts)).toEqual([]));
});

describe("a breakdown", () => {
  it("runs years oldest first and shows a missing year as 0", () => {
    const { title, rows } = breakdown(count());
    expect(title).toBe("Papers by completion year");
    expect(rows.map((r) => [r.label, r.count])).toEqual([["2022", 4], ["2023", 2], ["2024", 0], ["2025", 15]]);
  });

  it("runs names largest first, and papers with no value last", () => {
    const { title, rows } = breakdown(count({ group_by: "classification", ungrouped: 9, total: 18,
      groups: [{ value: "Civil", count: 2 }, { value: "Hydrology", count: 5 }, { value: "Marine", count: 2 }] }));
    expect(title).toBe("Papers by Area");
    expect(rows.map((r) => r.label)).toEqual(["Hydrology", "Civil", "Marine", "Not recorded"]);
  });

  it("says what was counted", () => {
    expect(breakdown(count()).scope).toBe("21 papers you can see");
    expect(breakdown(count({ filters: { year_from: 2022, year_to: 2025, classification: "Hydrology" } })).scope)
      .toBe("21 papers you can see that are in the Area “Hydrology” and were completed from 2022 to 2025");
  });

  it("asks about a group under the count's own filters", () => {
    const rows = breakdown(count({ filters: { classification: "Hydrology", is_ip: true, year_from: 2022 } })).rows;
    expect(rows[0].question).toBe(
      "Which papers are in the Area “Hydrology”, are flagged as IP and were completed in 2022?");
  });

  it.each([
    ["classification", "Hydrology", "Which papers are in the Area “Hydrology”?"],
    ["psced", "Engineering", "Which papers are in the PSCED area “Engineering”?"],
    ["record_type", "Project", "Which papers have the record type “Project”?"],
    ["publication_year", 2024, "Which papers were published in 2024?"],
  ] as const)("asks about a %s", (group_by, value, question) => {
    const other = typeof value === "number" ? 2025 : "Zoology";
    const { rows } = breakdown(count({ group_by, groups: [{ value, count: 3 }, { value: other, count: 1 }] }));
    expect(rows[0].question).toBe(question);
  });

  it("asks nothing about an empty year or papers with no value", () => {
    const rows = breakdown(count({ ungrouped: 3 })).rows;
    expect(rows.filter((r) => r.question === null).map((r) => r.label)).toEqual(["2024", "Not recorded"]);
  });
});

describe("the rows shown", () => {
  it("keeps the ten largest names, and every one when asked", () => {
    const data = breakdown(count({ group_by: "classification", groups: areas(12), ungrouped: 1 }));
    const some = shownRows(data, { order: "count", all: false });
    expect(some.rows.map((r) => r.label)).toEqual([..."LKJIHGFEDC"].map((c) => `Area ${c}`).concat("Not recorded"));
    expect(some.hidden).toBe(2);
    expect(shownRows(data, { order: "count", all: true })).toMatchObject({ hidden: 0 });
    // Ordering the names never changes which ones are kept.
    expect(shownRows(data, { order: "natural", all: false }).rows[0].label).toBe("Area C");
  });

  it("keeps the latest ten years", () => {
    const data = breakdown(count({ groups: [{ value: 2010, count: 1 }, { value: 2025, count: 3 }] }));
    const some = shownRows(data, { order: "natural", all: false });
    expect([some.rows[0].label, some.rows.at(-1)!.label, some.hidden]).toEqual(["2016", "2025", 6]);
  });
});

it.each([[6, 21, "29%"], [0, 21, "0%"], [1, 400, "<1%"], [21, 21, "100%"], [399, 400, ">99%"]])(
  "%i of %i is %s", (part, total, label) => expect(shareLabel(part, total)).toBe(label));
