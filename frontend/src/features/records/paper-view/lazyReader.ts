import { lazy } from "react";

// Lazy: pdf.js is large (its worker is over a megabyte) and most visits never open the reader.
export const PaperPdfReader = lazy(() =>
  import("./PaperPdfReader").then((m) => ({ default: m.PaperPdfReader })),
);
