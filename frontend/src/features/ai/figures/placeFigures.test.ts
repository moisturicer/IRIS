import { describe, expect, it } from "vitest";
import { captionNumber, namedFigures } from "./placeFigures";

describe("the number a caption prints", () => {
  it.each([
    ["Figure 5. Accuracy by training size", "5"],
    ["FIG. 3: The setup", "3"],
    ["Fig 4.1 System architecture", "4.1"],
    ["Figure 4-1 System architecture", "4.1"],
    ["Figure S2. Extra runs", "s2"],
    ["(a) LPAH vs SFR", null],
    ["As Figure 5 shows, accuracy rises", null],
    ["Supplementary Figure 5. Extra runs", null],
  ])("%s", (caption, number) => expect(captionNumber(caption)).toBe(number));
});

describe("the figures a sentence names", () => {
  it.each([
    ["Accuracy rises (Fig. 5).", ["5"]],
    ["Accuracy rises (Fig. 5a) and falls in Figure 6(b).", ["5", "6"]],
    ["See Figures 5, 6 and 7.", ["5", "6", "7"]],
    ["See Figs. 5 & 6.", ["5", "6"]],
    ["The system in Figure 4.1 has three parts.", ["4.1"]],
    ["Figure 5 and 12 other plots", ["5"]],
    ["Supplementary Figure 5 has more.", []],
    ["Extended Data Fig. 5 has more.", []],
    ["Table 5 has the figures for 2024.", []],
    ["Reconfigure 5 nodes.", []],
  ])("%s", (text, numbers) => expect(namedFigures(text)).toEqual(numbers));
});
