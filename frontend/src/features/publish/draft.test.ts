/**
 * Publish's pure rules (IR-408), as tables.
 */
import { describe, expect, it } from "vitest";

import { emptyMetadata } from "@/features/records/metadata/metadataSchema";

import { describeFailure, firstIncompleteStep, provisionalTitle, withoutPdfExtension } from "./draft";

describe("provisionalTitle", () => {
  it.each([
    ["My_Clearance-Study.pdf", "My Clearance Study"],
    ["thesis final.v2.PDF", "thesis final.v2"],
    ["  spaced__out--name .pdf", "spaced out name"],
    [".pdf", "Untitled manuscript"],
    // IR-1084: never a title that ends in ".pdf", however the name was doubled.
    ["paper.pdf.pdf", "paper"],
    ["Thesis.PDF.pdf", "Thesis"],
    ["My_Thesis.pdf .pdf", "My Thesis"],
    ["pdf.pdf", "pdf"],
  ])("%s → %s", (fileName, title) => {
    expect(provisionalTitle(fileName)).toBe(title);
    expect(title).not.toMatch(/\.pdf$/i);
  });
});

describe("withoutPdfExtension (IR-1084)", () => {
  it.each([
    ["My Thesis.pdf", "My Thesis"],
    ["My Thesis.PDF", "My Thesis"],
    ["My Thesis .pdf  ", "My Thesis"],
    ["paper.pdf.pdf", "paper"],
    [".pdf", ""],
    // Only a trailing extension: a title that mentions pdf is left whole.
    ["Reading a .pdf file", "Reading a .pdf file"],
    ["PDF parsing for theses", "PDF parsing for theses"],
    ["A study of pdf.js", "A study of pdf.js"],
  ])("%j → %j", (title, expected) => {
    expect(withoutPdfExtension(title)).toBe(expected);
  });
});

describe("firstIncompleteStep", () => {
  const complete = {
    ...emptyMetadata("Ada Reyes"),
    title: "Clearance-aware resubmission",
    abstract: "An abstract that is comfortably longer than thirty characters.",
    adviser: 21,
  };

  const cases: Array<{ label: string; draft: Parameters<typeof firstIncompleteStep>[0]; step: number }> = [
    { label: "no type", draft: { typeId: null, hasManuscript: true, values: complete }, step: 1 },
    { label: "no manuscript", draft: { typeId: 2, hasManuscript: false, values: complete }, step: 1 },
    { label: "no abstract", draft: { typeId: 2, hasManuscript: true, values: { ...complete, abstract: "" } }, step: 2 },
    {
      label: "no adviser",
      draft: { typeId: 2, hasManuscript: true, values: { ...complete, adviser: undefined as unknown as number } },
      step: 2,
    },
    { label: "the author as adviser", draft: { typeId: 2, hasManuscript: true, values: { ...complete, adviser: 7 } }, step: 2 },
    {
      label: "a Proposal with no completion or publication year",
      draft: { typeId: 1, isProposal: true, hasManuscript: true, values: { ...complete, year: undefined, publication_year: null } },
      step: 4,
    },
    {
      label: "a published Thesis without its year",
      draft: { typeId: 2, hasManuscript: true, values: { ...complete, previously_published: true, publication_year: null } },
      step: 2,
    },
    {
      label: "a Project without its completion year",
      draft: { typeId: 3, hasManuscript: true, values: { ...complete, year: undefined } },
      step: 2,
    },
    // Documents (step 3) never hold a draft back (IR-973, ADR-063 decision 3).
    { label: "everything", draft: { typeId: 2, hasManuscript: true, values: complete }, step: 4 },
  ];

  it.each(cases)("$label → step $step", ({ draft, step }) => {
    expect(firstIncompleteStep(draft, 7)).toBe(step);
  });

  it("never stops at an embargo question, which Publish no longer asks (IR-882)", () => {
    const draft = { typeId: null, hasManuscript: false, values: complete };

    expect(firstIncompleteStep(draft, 7)).toBe(1);
  });
});

describe("describeFailure", () => {
  it("separates the message from the field errors", () => {
    const failure = describeFailure(
      { response: { status: 400, data: { detail: "Not yet.", title: ["Too short.", "Really."] } } },
      "fallback",
    );
    expect(failure).toEqual({ message: "Not yet.", fields: { title: "Too short. Really." }, network: false });
  });

  it("uses the fallback when the server gives only field errors", () => {
    expect(describeFailure({ response: { data: { adviser: ["Required."] } } }, "Fallback.").message).toBe("Fallback.");
  });

  // IR-610: a server error with nothing readable in it named the file, not the server.
  it.each([
    ["a 500 with an empty body", 500, ""],
    ["a 502 with an HTML body", 502, "<html><body><h1>502 Bad Gateway</h1></body></html>"],
    ["a 504 with no body", 504, undefined],
    ["a 502 with a proxy's plain-text body", 502, "upstream connect error or disconnect/reset before headers"],
  ])("says IRIS is not responding for %s", (_label, status, data) => {
    const failure = describeFailure({ response: { status, data } }, "The upload failed.");
    expect(failure.message).toMatch(/IRIS isn't responding/);
    expect(failure.network).toBe(false);
  });

  it.each([
    ["an empty body", ""],
    ["nginx's error page", "<html><head><title>413 Request Entity Too Large</title></head></html>"],
  ])("says it is too large for a 413 with %s", (_label, data) => {
    const failure = describeFailure({ response: { status: 413, data } }, "The upload failed.");
    expect(failure.message).toMatch(/too large/);
  });

  it("shows a short plain reply from IRIS itself, trimmed", () => {
    expect(describeFailure({ response: { status: 400, data: "Bad request.\n\n" } }, "fallback").message).toBe("Bad request.");
  });

  it("keeps the server's own message over the status", () => {
    const failure = describeFailure({ response: { status: 503, data: { detail: "Down for maintenance." } } }, "fallback");
    expect(failure.message).toBe("Down for maintenance.");
  });

  it("keeps the fallback for a 400 that carries only field errors", () => {
    const failure = describeFailure({ response: { status: 400, data: { abstract_file: ["Only PDF files are accepted."] } } }, "Fallback.");
    expect(failure).toEqual({ message: "Fallback.", fields: { abstract_file: "Only PDF files are accepted." }, network: false });
  });

  it("says the network failed when there was no response at all", () => {
    const failure = describeFailure(new Error("Network Error"), "fallback");
    expect(failure.network).toBe(true);
    expect(failure.message).toMatch(/couldn't reach IRIS/);
  });
});
