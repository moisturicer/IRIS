/**
 * Reads a CIT-U proposal sheet in the browser (IR-1469). The file never leaves
 * the device: it only fills in the form, and the person checks it there.
 */
import type { Draft } from "./words";

export const MAX_SHEET_BYTES = 20 * 1024 * 1024;
/** A sheet is one or two pages. A longer file is read this far. */
const MAX_PAGES = 10;

export type SheetProblem = "not_pdf" | "too_large" | "locked" | "no_text" | "no_headings" | "unreadable";

export const SHEET_PROBLEM: Record<SheetProblem, string> = {
  not_pdf: "That isn't a PDF. Export the sheet as a PDF, then choose it again.",
  too_large: "That file is over 20 MB. Export the sheet as a smaller PDF, or type it instead.",
  locked: "That PDF has a password. Save a copy without one, then choose it again.",
  no_text: "There's no text in that PDF. It may be a scan or a photo. Export the sheet as a PDF again, or type it instead.",
  no_headings: "IRIS couldn't find the proposal sheet's headings in that PDF. Choose another file, or type it instead.",
  unreadable: "IRIS couldn't open that PDF. It may be damaged. Export it again, or type it instead.",
};

export class SheetError extends Error {
  constructor(readonly problem: SheetProblem) {
    super(SHEET_PROBLEM[problem]);
  }
}

type Sheet = Omit<Draft, "have" | "need">;
type Part = keyof Sheet | "features" | "other";

/** The sheet's headings, however a cell wraps them. The longer wording comes first. */
const HEADINGS: [Part, RegExp][] = [
  ["proponents", /names?\s+of\s+(?:the\s+)?proponents?(?:\s*\(\s*programs?\s*\))?|proponents?(?=\s*:)/],
  ["title", /title\s+of\s+(?:the\s+)?research(?:\s+project)?|(?:project|research)\s+title/],
  ["text", /brief\s+description(?:\s+of\s+(?:the\s+)?(?:research(?:\s+project)?|project))?|abstract(?=\s*[:\n])/],
  ["keywords", /key\s?words?(?=\s*[:\n]|\s+[A-Z])/],
  ["features", /features?(?=\s*[:\n])/],
  ["adviser", /(?:approved|noted|endorsed)\s+by|(?:research\s+)?advis[eo]r(?=\s*:)/],
  ["other", /(?:date|received\s+by|prepared\s+by|submitted\s+by|remarks)(?=\s*[:\n])/],
];
const ANY_HEADING = new RegExp(`^[ \\t]*(?:${HEADINGS.map(([, one]) => `(${one.source})`).join("|")})[ \\t]*:?`, "gim");

const oneLine = (text: string) => text.replace(/\s+/g, " ").trim();
/** Lines a page broke become one again. A blank line or a bullet starts a new one. */
const unwrapped = (text: string) =>
  text.split(/\n\s*\n|\n(?=\s*(?:[•●▪◦*-]|\d+[.)])\s)/).map(oneLine).filter(Boolean).join("\n\n");

/** "Mia Sample (BSCS)" on each line becomes "Mia Sample, Juan Sample". */
const names = (text: string) =>
  text.split(/\n|;/).map((line) => oneLine(line.replace(/\([^)]*\)/g, "").replace(/^\s*(?:\d+[.)]|[•●-])\s*/, "")))
    .map((name) => name.replace(/,+$/, "")).filter(Boolean).join(", ");

/** The name signed under "Approved by", not the rule above it or the role below it. */
function signer(text: string): string {
  const line = text.split("\n").map(oneLine)
    .find((one) => /[a-z]{2}/i.test(one) && !/^(?:research\s+)?advis[eo]r\b|signature|printed\s+name|^date\b/i.test(one));
  return (line ?? "").replace(/_+/g, "").replace(/\s*[,/-]?\s*(?:research\s+)?advis[eo]r$/i, "").trim();
}

/** The parts of a sheet's text, or `null` when it has neither a title nor a description. */
export function parseSheet(text: string): Sheet | null {
  const found = [...text.matchAll(ANY_HEADING)];
  const parts: Partial<Record<Part, string>> = {};
  found.forEach((match, at) => {
    const part = HEADINGS[match.slice(1).findIndex(Boolean)][0];
    const body = text.slice(match.index + match[0].length, found[at + 1]?.index).trim();
    // A second heading of the same name, such as a second signature, never replaces the first.
    if (!parts[part]) parts[part] = body;
  });
  if (!parts.title && !parts.text) return null;
  const features = unwrapped(parts.features ?? "");
  return {
    title: oneLine(parts.title ?? ""),
    text: [unwrapped(parts.text ?? ""), features && `Features:\n\n${features}`].filter(Boolean).join("\n\n"),
    keywords: oneLine(parts.keywords ?? "").replace(/[.;]$/, ""),
    proponents: names(parts.proponents ?? ""),
    adviser: signer(parts.adviser ?? ""),
  };
}

export async function readSheet(file: File): Promise<Sheet> {
  if (file.type !== "application/pdf" && !/\.pdf$/i.test(file.name)) throw new SheetError("not_pdf");
  if (file.size > MAX_SHEET_BYTES) throw new SheetError("too_large");
  // pdf.js is large, so it loads only once there is a file to read.
  const { loadPdfDocument, pageText } = await import("@/lib/pdf");
  let pdf;
  try {
    pdf = await loadPdfDocument(await file.arrayBuffer());
  } catch (error) {
    throw new SheetError((error as Error)?.name === "PasswordException" ? "locked" : "unreadable");
  }
  try {
    let text = "";
    for (let page = 1; page <= Math.min(pdf.document.numPages, MAX_PAGES); page += 1) {
      const runs = await pageText(await pdf.document.getPage(page));
      text += `${runs.map((run) => run.str + (run.eol ? "\n" : "")).join("")}\n`;
    }
    if (!text.trim()) throw new SheetError("no_text");
    const sheet = parseSheet(text);
    if (!sheet) throw new SheetError("no_headings");
    return sheet;
  } catch (error) {
    throw error instanceof SheetError ? error : new SheetError("unreadable");
  } finally {
    await pdf.destroy();
  }
}
