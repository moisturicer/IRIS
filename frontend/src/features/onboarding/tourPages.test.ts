/**
 * The tour table (IR-1392): which tours exist, who each is for, and the list
 * Settings › Help shows each role. One table feeds both the hook and the list,
 * so a role is offered and listed the same tours.
 */
import { describe, expect, it } from "vitest";

import { ROLES } from "@/lib/constants";

import { TOUR_KEYS } from "./tourKeys";
import { isTourFor, PAGE_TOURS, tourOf, toursFor } from "./tourPages";

describe("the tour table", () => {
  it("names each built tour once, under a key the server knows", () => {
    const keys = PAGE_TOURS.map((t) => t.key);
    expect(new Set(keys).size).toBe(keys.length);
    for (const key of keys) expect(TOUR_KEYS).toContain(key);
  });

  it("gives Students the seven student tours, in Help's order", () => {
    expect(toursFor(ROLES.STUDENT).map((t) => t.key)).toEqual(
      ["discover", "publish", "library", "ask", "calls", "guidelines", "notifications"],
    );
    expect(tourOf("publish")).toMatchObject({ page: "Publish", label: "Publish tour", href: "/?publish=new&tour=publish" });
  });

  it.each(Object.values(ROLES))("lists for %s only tours that are for it", (role) => {
    for (const t of toursFor(role)) expect(t.roles).toContain(role);
    for (const t of PAGE_TOURS) expect(isTourFor(t.key, role)).toBe(t.roles.includes(role));
  });

  it("lists nothing for an account still waiting for a role", () => {
    expect(toursFor(null)).toEqual([]);
    expect(toursFor(undefined)).toEqual([]);
    expect(isTourFor("discover", null)).toBe(false);
  });

  it("a key with no tour built yet is for no one", () => {
    expect(tourOf("reviews")).toBeUndefined();
    expect(isTourFor("reviews", ROLES.ADVISER)).toBe(false);
  });
});
