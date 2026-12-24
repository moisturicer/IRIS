/** The `/vitest` entry point registers the matchers and their types, so `tsc` knows them. */
import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

import { forgetReferenceLists } from "@/api/referenceLists";

// Without this, markup stays in the shared `document` and the next `getByRole` is ambiguous.
afterEach(() => {
  cleanup();
  // Reference lists are kept per session (IR-1249): each test starts with none.
  forgetReferenceLists();
});
