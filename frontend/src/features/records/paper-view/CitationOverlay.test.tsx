/**
 * The rectangles a citation highlights (IR-334, IR-335): each sits at exactly the fraction of the page given.
 * The boxes are `aria-hidden`, so queries scope to that wrapper.
 */
import { describe, expect, it } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { render } from "@/test/render";
import type { Region } from "@/types/ai";

import { CitationOverlay } from "./CitationOverlay";

function boxes(container: HTMLElement): HTMLDivElement[] {
  return Array.from(container.querySelectorAll<HTMLDivElement>("[aria-hidden='true'] > div"));
}

describe("the citation highlight overlay", () => {
  it("positions a region as a percentage of the page, not a pixel value", () => {
    const regions: Region[] = [{ page: 4, left: 0.1, top: 0.2, right: 0.6, bottom: 0.3 }];
    const { container } = render(<CitationOverlay regions={regions} />);

    // `(0.3 - 0.2) * 100` is `9.999999999999998`, so compare with `parseFloat`, not strings.
    const [box] = boxes(container);
    expect(parseFloat(box.style.left)).toBeCloseTo(10);
    expect(parseFloat(box.style.top)).toBeCloseTo(20);
    expect(parseFloat(box.style.width)).toBeCloseTo(50);
    expect(parseFloat(box.style.height)).toBeCloseTo(10);
  });

  it("draws one box per region", () => {
    const regions: Region[] = [
      { page: 4, left: 0.1, top: 0.1, right: 0.3, bottom: 0.2 },
      { page: 4, left: 0.5, top: 0.5, right: 0.7, bottom: 0.6 },
    ];
    const { container } = render(<CitationOverlay regions={regions} />);

    expect(boxes(container)).toHaveLength(2);
  });

  it("draws nothing for an empty region list -- the honest state for a recovered no-rectangle passage", () => {
    const { container } = render(<CitationOverlay regions={[]} />);

    expect(container.firstChild).toBeNull();
  });

  it("is hidden from assistive tech -- decorative, the citation link already names the page", () => {
    const regions: Region[] = [{ page: 4, left: 0.1, top: 0.1, right: 0.3, bottom: 0.2 }];
    const { container } = render(<CitationOverlay regions={regions} />);

    expect(container.querySelector("[aria-hidden='true']")).toBeTruthy();
  });

  it("has no serious or critical accessibility violations", async () => {
    const regions: Region[] = [{ page: 4, left: 0.1, top: 0.1, right: 0.3, bottom: 0.2 }];
    const { container } = render(<CitationOverlay regions={regions} />);

    await expectNoBlockingA11yViolations(container);
  });
});
