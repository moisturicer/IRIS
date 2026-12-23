/** What a figure in an answer shows of its caption (IR-1451). Forms taken from printed captions. */
import { describe, expect, it } from "vitest";

import { shortCaption } from "./shortCaption";

describe("shortCaption", () => {
  it.each([
    ["Figure 1. Overview of the steps. Flowchart elements are joined.", "Figure 1. Overview of the steps."],
    ["Fig. 1: An overview of the pointings. The regions are red.", "Fig. 1: An overview of the pointings."],
    ["Fig. 10. Testbench structure.\nThe DUT is preceded by two buffers.", "Fig. 10. Testbench structure."],
    ["FIG. C1. Mean rates. Top: all.", "FIG. C1. Mean rates."],
    ["Figure 2.E: Confusion matrices. Rows are true.", "Figure 2.E: Confusion matrices."],
    ["Fig. A.4: Leakage solutions. The left plot is one night.", "Fig. A.4: Leakage solutions."],
    ["Fig. 4(b). Delay gate. Braces mark groups.", "Fig. 4(b). Delay gate."],
    ["Fig. 4 Implemented gate. It has one output.", "Fig. 4 Implemented gate."],
    ["Supplementary Figure S2. Reference plots. (A) Energy.", "Supplementary Figure S2. Reference plots."],
    ["Table 2. Fit results. Errors are one sigma.", "Table 2. Fit results."],
    ["Figure 1. General view. (a) Architecture.", "Figure 1. General view."],
  ])("keeps the label and the sentence after it: %s", (caption, shown) => {
    expect(shortCaption(caption)).toBe(shown);
  });

  it.each([
    ["Figure 3. The diagram of S. Juneau et al. (2011) redrawn. Arrows are limits.", "Figure 3. The diagram of S. Juneau et al. (2011) redrawn."],
    ["Fig. 5. Images made as in Sec. 3 and Fig. A2. Each has a scale.", "Fig. 5. Images made as in Sec. 3 and Fig. A2."],
    ["Figure 6. Error at 0.5 m vs. Depth. Lower is better.", "Figure 6. Error at 0.5 m vs. Depth."],
  ])("does not end at a shortened word, an initial or a decimal: %s", (caption, shown) => {
    expect(shortCaption(caption)).toBe(shown);
  });

  it.each(["Figure 2. Bag size and the bound", "Figure 7.", "A cat in a shoe rack", ""])(
    "leaves a caption of one sentence or less whole: %s", (caption) => {
      expect(shortCaption(caption)).toBe(caption);
    });
});
