// IR-910: `matrixRoutes.json` lists the screens e2e/smoke/viewport-matrix.spec.ts covers; it lives here so
// this test reads only its own stack (CODING_STANDARDS X1). Adding or removing a route fails this test.
import type { RouteObject } from "react-router-dom";
import { describe, expect, it } from "vitest";
import matrixRoutes from "./matrixRoutes.json";
import { routes } from "./index";
import { REDIRECTS } from "./redirects";

function screenPatterns(list: RouteObject[], base = ""): string[] {
  return list.flatMap((route) => {
    const own = route.path ? `${base}/${route.path}`.replace(/\/+/g, "/") : base;
    const below = route.children ? screenPatterns(route.children, own) : [];
    // A leaf, or an index route, is a page; a pathless layout or a guard is not.
    const isPage = (route.index || !route.children) && (route.path !== undefined || route.index);
    return isPage ? [own || "/", ...below] : below;
  });
}

describe("viewport matrix routes (IR-910)", () => {
  // A retired address only moves the visitor on; the page it lands on is a screen of its own.
  const retired = new Set(REDIRECTS.map((r) => `/${r.path}`));
  const routed = [...new Set(screenPatterns(routes))]
    .filter((pattern) => !retired.has(pattern))
    .map((pattern) => (pattern === "/*" ? "*" : pattern))
    .sort();

  it("lists every routed screen", () => {
    expect(routed.filter((p) => !matrixRoutes.includes(p)), "routes missing from matrixRoutes.json").toEqual([]);
  });

  it("lists no route the router lacks", () => {
    expect(matrixRoutes.filter((p) => !routed.includes(p)), "matrixRoutes.json entries with no route").toEqual([]);
  });
});
