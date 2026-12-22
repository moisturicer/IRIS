import { createElement } from "react";
import { render } from "@testing-library/react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { describe, expect, it } from "vitest";
import type { ExactCount } from "./breakdown";
import { COUNT_ELEMENT, namedGroups, remarkCounts } from "./placeCounts";

const areas: ExactCount = { total: 40, filters: {}, group_by: "classification", ungrouped: 0, groups: [
  { value: "active learning", count: 5 }, { value: "astrophysics-of-galaxies", count: 10 }, { value: "econometrics", count: 5 }] };
const years: ExactCount = { total: 90, filters: {}, group_by: "year", ungrouped: 0,
  groups: [2018, 2022, 2023, 2024, 2025, 2026].map((value) => ({ value, count: 15 })) };
const recent: ExactCount = { ...years, total: 21, filters: { year_from: 2022, year_to: 2026 }, groups: years.groups.slice(1) };

/** The answer's top-level blocks, a chart as `count:<index>`. */
function blocks(markdown: string, counts: ExactCount[]): string[] {
  const { container } = render(createElement(ReactMarkdown, { remarkPlugins: [remarkGfm, [remarkCounts, { counts }]] }, markdown));
  return [...container.children].map((el) => {
    const name = el.tagName.toLowerCase();
    return name === COUNT_ELEMENT ? `count:${el.getAttribute("data-count")}` : name;
  });
}

describe("where a chart goes", () => {
  it("sits under the paragraph that names the groups", () => {
    expect(blocks("Hello.\n\nAstrophysics of galaxies has 10 papers and econometrics 5.\n\nBye.", [areas]))
      .toEqual(["p", "p", "count:0", "p"]);
  });

  it("sits under a whole list or table, not inside it", () => {
    expect(blocks("- Astrophysics of galaxies: 10\n- Active learning: 5", [areas])).toEqual(["ul", "count:0"]);
    expect(blocks("| Area | Papers |\n|---|---|\n| Econometrics | 5 |\n| Active learning | 5 |", [areas])).toEqual(["table", "count:0"]);
  });

  it.each([
    ["one Area", "There are 10 papers under astrophysics of galaxies."],
    ["none", "Marine Biology is not among the 40 records you can see."],
    ["groups in separate paragraphs", "Econometrics has 5.\n\nActive learning has 5."],
    ["groups only inside code", "See `econometrics` and `active learning`."],
  ])("shows nothing for an answer that names %s", (_name, answer) => {
    expect(blocks(answer, [areas])).not.toContain("count:0");
  });

  it("shows a count once", () => {
    const line = "Econometrics and active learning have 5 each.";
    expect(blocks(`${line}\n\n${line}`, [areas])).toEqual(["p", "count:0", "p"]);
  });

  it("picks the count whose total the answer states among two by the same field", () => {
    expect(blocks("There are 21 recent papers, completed 2022–2026.", [years, recent])).toEqual(["p", "count:1"]);
  });

  it("shows two counts at most, the most fully named first", () => {
    const type: ExactCount = { ...areas, group_by: "record_type", groups: [{ value: "Project", count: 3 }, { value: "Proposal", count: 37 }] };
    const answer = "Econometrics, active learning, Projects and Proposals, from 2022 to 2026.";
    expect(blocks(answer, [areas, type, recent])).toEqual(["p", "count:1", "count:0"]);
  });
});

describe("the groups a text names", () => {
  it.each([
    ["Three Projects and two Proposals", ["Project", "Proposal"], 2],
    ["Papers in Engineering Education", ["Engineering", "Engineering Education"], 1],
    ["Papers in Engineering and Engineering Education", ["Engineering", "Engineering Education"], 2],
    ["47 as Thesis / Research", ["Thesis / Research", "Project"], 1],
    ["Pre-2022 and post2023", [2022, 2023], 1],
    ["Biología marina y química", ["Biología marina", "Química"], 2],
  ])("%s", (text, values, named) => expect(namedGroups(text, values)).toBe(named));
});
