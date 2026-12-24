/**
 * `safeRedirectPath` (IR-236) is what stops the login screen being an open redirector; most cases here are
 * strings that look like in-app paths and aren't.
 */
import { describe, expect, it } from "vitest";

import { safeRedirectPath } from "./redirectTarget";

describe("safeRedirectPath", () => {
  it("accepts an in-app path", () => {
    expect(safeRedirectPath("/records/42")).toBe("/records/42");
  });

  it("keeps the query string and the fragment", () => {
    // The query carries a queue's filters, so it must survive.
    expect(safeRedirectPath("/review?status=pending&office=ktto#row-3")).toBe(
      "/review?status=pending&office=ktto#row-3",
    );
  });

  it("accepts the root path", () => {
    expect(safeRedirectPath("/")).toBe("/");
  });

  it("rejects an absolute URL to another origin", () => {
    expect(safeRedirectPath("https://evil.example/steal")).toBeNull();
  });

  it("rejects an absolute URL back to our own origin", () => {
    // Even a same-origin absolute URL is refused: the guard never produces one.
    expect(safeRedirectPath(`${window.location.origin}/records/42`)).toBeNull();
  });

  it("rejects a protocol-relative URL", () => {
    // `//evil.example` passes a naive `startsWith("/")` check.
    expect(safeRedirectPath("//evil.example/steal")).toBeNull();
  });

  it("rejects the backslash spelling of a protocol-relative URL", () => {
    // WHATWG URL parsing treats a backslash as a slash for http(s), so
    // `/\evil.example` resolves to `//evil.example`.
    expect(safeRedirectPath("/\\evil.example/steal")).toBeNull();
    expect(safeRedirectPath("\\\\evil.example/steal")).toBeNull();
  });

  it("rejects a protocol-relative URL smuggled past the check with a control character", () => {
    // Browsers strip tab, newline and CR before parsing, so `/<tab>/evil.example` goes to `//evil.example`.
    expect(safeRedirectPath("/\t/evil.example")).toBeNull();
    expect(safeRedirectPath("/\n/evil.example")).toBeNull();
    expect(safeRedirectPath("  //evil.example")).toBeNull();
  });

  it("rejects a protocol-relative URL assembled out of dot segments", () => {
    // `new URL` turns `/..//evil.example` into pathname `//evil.example`, so the check must run on the output.
    expect(safeRedirectPath("/..//evil.example")).toBeNull();
    expect(safeRedirectPath("/../..//evil.example")).toBeNull();
    expect(safeRedirectPath("/a/../..//evil.example/steal")).toBeNull();
  });

  it("still accepts a path whose dot segments resolve to somewhere in-app", () => {
    // The fix must not be "reject anything containing `..`" -- that would also
    // throw away destinations that are perfectly fine once resolved.
    expect(safeRedirectPath("/review/12/../13")).toBe("/review/13");
  });

  it("rejects a javascript: URL", () => {
    expect(safeRedirectPath("javascript:alert(1)")).toBeNull();
  });

  it("rejects a data: URL", () => {
    expect(safeRedirectPath("data:text/html,<script>alert(1)</script>")).toBeNull();
  });

  it("rejects a bare relative path", () => {
    // Not hostile, but relative paths depend on the current URL.
    expect(safeRedirectPath("records/42")).toBeNull();
    expect(safeRedirectPath("../admin/audit")).toBeNull();
  });

  it("rejects the auth screens, which would be a loop", () => {
    expect(safeRedirectPath("/login")).toBeNull();
    expect(safeRedirectPath("/login?reason=session_expired")).toBeNull();
    expect(safeRedirectPath("/signup")).toBeNull();
  });

  it("rejects anything that is not a non-empty string", () => {
    expect(safeRedirectPath(undefined)).toBeNull();
    expect(safeRedirectPath(null)).toBeNull();
    expect(safeRedirectPath("")).toBeNull();
    expect(safeRedirectPath("   ")).toBeNull();
    expect(safeRedirectPath(42)).toBeNull();
    expect(safeRedirectPath({ from: "/records/42" })).toBeNull();
  });
});
