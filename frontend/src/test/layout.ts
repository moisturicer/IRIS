/**
 * jsdom has no layout, so `tabbableWithin` finds nothing and the focus trap goes untested (IR-516). One
 * client rect per element stands in for "rendered". Call `mockRestore()` on the returned spy.
 */
import { vi } from "vitest";

export function pretendLaidOut() {
  return vi
    .spyOn(HTMLElement.prototype, "getClientRects")
    .mockReturnValue({ length: 1 } as unknown as DOMRectList);
}
