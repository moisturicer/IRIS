import { describe, expect, it } from "vitest";

import { choosableAreas } from "./areas";

const AREAS = [
  { id: 1, name: "AI", retired: false },
  { id: 2, name: "IoT", retired: true },
  { id: 3, name: "Energy" },
];

describe("which Areas a picker offers (IR-1397)", () => {
  it("leaves a retired Area out", () => {
    expect(choosableAreas(AREAS).map((a) => a.id)).toEqual([1, 3]);
  });

  it("keeps a retired Area the paper or Call already has", () => {
    expect(choosableAreas(AREAS, [2, null]).map((a) => a.id)).toEqual([1, 2, 3]);
  });
});
