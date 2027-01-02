/** Reading a proposal sheet in the browser (IR-1469). Every name and text is made up. */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { loadPdfDocument, pageText } from "@/lib/pdf";

import { MAX_SHEET_BYTES, parseSheet, readSheet } from "./sheet";

vi.mock("@/lib/pdf", () => ({ loadPdfDocument: vi.fn(), pageText: vi.fn() }));

const SHEET = `PROPOSAL SHEET
Name of Proponent (Program)
Mia Sample (BSCS)
2. Juan Sample (BSIT)
Keywords: Mango, Leaf disease,
Phone camera
Title of the Research
Project: Phone check for sick
mango leaves
Brief Description of the Research Project
We will build a phone app that checks a leaf photo. It names the disease
and what to do next.
Features
• Takes a photo of a leaf
• Works without a signal
APPROVED BY:
_______________
Ana Sample, PhD
Research Adviser
Date: `;

describe("parseSheet", () => {
  it("finds each part, however its heading is wrapped", () => {
    expect(parseSheet(SHEET)).toEqual({
      title: "Phone check for sick mango leaves",
      text: "We will build a phone app that checks a leaf photo. It names the disease and what to do next.\n\n"
        + "Features:\n\n• Takes a photo of a leaf\n\n• Works without a signal",
      keywords: "Mango, Leaf disease, Phone camera",
      proponents: "Mia Sample, Juan Sample",
      adviser: "Ana Sample, PhD",
    });
  });

  it("isn't fooled by a heading's word inside a sentence", () => {
    const sheet = parseSheet("Project Title: Rice drying\nAbstract:\nThe key features of drying are heat\nand air. We test both.");
    expect(sheet).toMatchObject({ title: "Rice drying", text: "The key features of drying are heat and air. We test both." });
  });

  it("is null when there is neither a title nor a description", () => {
    expect(parseSheet("Minutes of the meeting\nEveryone agreed.")).toBeNull();
  });
});

describe("readSheet", () => {
  const destroy = vi.fn();
  const pdf = (name = "sheet.pdf", size = 10) => {
    const file = new File(["%PDF"], name, { type: "application/pdf" });
    Object.defineProperty(file, "size", { value: size });
    file.arrayBuffer = () => Promise.resolve(new ArrayBuffer(4));
    return file;
  };
  const holding = (text: string) => {
    vi.mocked(loadPdfDocument).mockResolvedValue({ document: { numPages: 1, getPage: () => Promise.resolve({}) }, destroy } as never);
    vi.mocked(pageText).mockResolvedValue(text.split("\n").map((str) => ({ str, eol: true, top: 0, bottom: 0 })));
  };
  beforeEach(() => { vi.resetAllMocks(); });

  it("reads the sheet's text and lets the document go", async () => {
    holding(SHEET);
    await expect(readSheet(pdf())).resolves.toMatchObject({ title: "Phone check for sick mango leaves" });
    expect(destroy).toHaveBeenCalledOnce();
  });

  it.each<[string, () => File, RegExp]>([
    ["a file that isn't a PDF", () => new File(["x"], "sheet.docx"), /isn't a PDF/],
    ["a file that is too large", () => pdf("sheet.pdf", MAX_SHEET_BYTES + 1), /over 20 MB/],
    ["a locked PDF", () => { vi.mocked(loadPdfDocument).mockRejectedValue(Object.assign(new Error(), { name: "PasswordException" })); return pdf(); }, /has a password/],
    ["a damaged PDF", () => { vi.mocked(loadPdfDocument).mockRejectedValue(new Error("bad")); return pdf(); }, /couldn't open/],
    ["a scan", () => { holding(" \n "); return pdf(); }, /no text in that PDF/],
    ["another kind of document", () => { holding("Minutes\nEveryone agreed."); return pdf(); }, /couldn't find the proposal sheet's headings/],
  ])("says what is wrong with %s", async (_name, file, message) => {
    await expect(readSheet(file())).rejects.toThrow(message);
  });
});
