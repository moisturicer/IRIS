/**
 * A square bracket in a formula or code is never a citation (IR-1437).
 *
 * The cases are shared with Django and the AI runtime, which read the same
 * file: `ai/tests/fixtures/answer_text_cases.json`.
 */
import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

import { renderScreen, screen } from "@/test/render";

import { CitationText } from "./CitationText";

interface Case { name: string; shown: string; protected: string[]; markers: number[] }

const cases = JSON.parse(readFileSync("../ai/tests/fixtures/answer_text_cases.json", "utf8")) as Case[];

const citations = [1, 2, 3].map((marker) => ({ marker, record_id: 7, chunk_id: marker, page: 4 }));

/** The source of every formula and piece of code on the page. */
const sources = (root: HTMLElement) =>
  [...root.querySelectorAll("annotation, code")].map((node) => node.textContent ?? "");

describe("the cases every reader of an answer shares", () => {
  it.each(cases)("$name", ({ shown, protected: held, markers }) => {
    const { container } = renderScreen(<CitationText text={shown} citations={citations} />);

    expect(screen.queryAllByRole("link").map((chip) => chip.textContent)).toEqual(markers.map(String));
    const found = sources(container);
    expect(found).toHaveLength(held.length);
    held.forEach((source, index) => expect(found[index]).toContain(source));
    expect(container.textContent).not.toContain("iris-citation");
  });
});

describe("brackets beside a citation", () => {
  it("shows a cube root as a cube root", () => {
    const { container } = renderScreen(<CitationText text={"It is $\\sqrt[3]{v}$ [1]."} citations={citations} />);

    expect(container.querySelector("mroot")).not.toBeNull();
  });

  it("keeps the parenthesis that follows a citation", () => {
    const { container } = renderScreen(<CitationText text="Floods rose [1](Smith)." citations={citations} />);

    expect(screen.getByRole("link").textContent).toBe("1");
    expect(container.textContent).toBe("Floods rose 1(Smith).");
  });

  it("leaves code alone while the answer is still arriving", () => {
    const { container } = renderScreen(<CitationText text={"Read `x[0]` first [1]."} citations={[]} streaming />);

    expect(container.querySelector("code")?.textContent).toBe("x[0]");
    expect(container.textContent).toBe("Read x[0] first .");
  });
});
