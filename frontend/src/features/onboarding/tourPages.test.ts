/**
 * The tour table (IR-1392): which tours exist, who each is for, and the list
 * Settings › Help shows each role. One table feeds both the hook and the list,
 * so a role is offered and listed the same tours.
 */
import { describe, expect, it } from "vitest";

import { ROLES } from "@/lib/constants";
import type { ReviewAccess } from "@/types/auth";

import { TOUR_KEYS } from "./tourKeys";
import { isTourFor, PAGE_TOURS, tourOf, toursFor } from "./tourPages";

describe("the tour table", () => {
  it("names each built tour once, under a key the server knows", () => {
    const keys = PAGE_TOURS.map((t) => t.key);
    expect(new Set(keys).size).toBe(keys.length);
    for (const key of keys) expect(TOUR_KEYS).toContain(key);
  });

  it("gives Students the seven student tours, in Help's order", () => {
    expect(toursFor({ role: ROLES.STUDENT }).map((t) => t.key)).toEqual(
      ["discover", "publish", "library", "ask", "calls", "guidelines", "notifications"],
    );
    expect(tourOf("publish")).toMatchObject({ page: "Publish", label: "Publish tour", href: "/?publish=new&tour=publish" });
  });

  it.each(Object.values(ROLES))("lists for %s only tours that are for it", (role) => {
    const reader = { role, reviewAccess: { my_reviews: true, offices: [], is_coordinator: true } as ReviewAccess };
    for (const t of toursFor(reader)) expect(t.roles).toContain(role);
    for (const t of PAGE_TOURS) {
      if (!t.roles.includes(role)) expect(isTourFor(t.key, reader)).toBe(false);
    }
  });

  it("lists nothing for an account still waiting for a role", () => {
    expect(toursFor({ role: null })).toEqual([]);
    expect(toursFor({ role: undefined })).toEqual([]);
    expect(isTourFor("discover", { role: null })).toBe(false);
  });

  // Was "a key with no tour built yet is for no one", on "setup": since IR-1394
  // every key the server knows has its tour.
  it("every key the server knows has its tour (IR-1394)", () => {
    expect(TOUR_KEYS.filter((key) => !tourOf(key))).toEqual([]);
  });
});

describe("RDCO's Setup and the System Admin's tours (IR-1394)", () => {
  const none = { my_reviews: false, offices: [], is_coordinator: false } as ReviewAccess;

  it("Setup is every RDCO account's, and no one else's", () => {
    expect(isTourFor("setup", { role: ROLES.RDCO, reviewAccess: none })).toBe(true);
    for (const role of [ROLES.ITSO, ROLES.ADVISER, ROLES.STUDENT, ROLES.SYSTEM_ADMIN]) {
      expect(isTourFor("setup", { role, reviewAccess: none })).toBe(false);
    }
    expect(tourOf("setup")).toMatchObject({ page: "Setup", label: "Setup tour", href: "/rdco/setup?tour=setup" });
  });

  it("lists an RDCO coordinator Setup after the review tours", () => {
    const coordinator = { my_reviews: true, offices: ["rdco"], is_coordinator: true } as ReviewAccess;
    expect(toursFor({ role: ROLES.RDCO, reviewAccess: coordinator }).map((t) => t.key))
      .toEqual(["reviews", "review", "office_console", "setup"]);
  });

  it("lists the System Admin Users, Retention and Audit Log, with their links", () => {
    expect(toursFor({ role: ROLES.SYSTEM_ADMIN, reviewAccess: none }).map((t) => [t.key, t.page, t.href])).toEqual([
      ["admin_users", "Users", "/admin/users?tour=admin_users"],
      ["retention", "Retention", "/admin/retention?tour=retention"],
      ["audit", "Audit Log", "/admin/audit?tour=audit"],
    ]);
  });

  it.each(["admin_users", "retention", "audit"] as const)("%s is the System Admin's alone", (key) => {
    for (const role of [ROLES.RDCO, ROLES.ITSO, ROLES.ADVISER, ROLES.STUDENT]) {
      expect(isTourFor(key, { role, reviewAccess: none })).toBe(false);
    }
  });
});

describe("the reviewers' tours (IR-1393)", () => {
  const work = (coordinator = false): ReviewAccess => ({ my_reviews: true, offices: ["itso"], is_coordinator: coordinator });

  it.each([ROLES.ADVISER, ROLES.ITSO, ROLES.IERC, ROLES.KTTO, ROLES.RDCO])(
    "My Reviews is for %s with review work, as the sidebar shows it", (role) => {
      expect(isTourFor("reviews", { role, reviewAccess: work() })).toBe(true);
      expect(isTourFor("reviews", { role, reviewAccess: { my_reviews: false, offices: [], is_coordinator: false } as ReviewAccess })).toBe(false);
      expect(isTourFor("reviews", { role })).toBe(false);
    },
  );

  it("My Reviews is never a Student's or the System Admin's", () => {
    expect(isTourFor("reviews", { role: ROLES.STUDENT, reviewAccess: work() })).toBe(false);
    expect(isTourFor("reviews", { role: ROLES.SYSTEM_ADMIN, reviewAccess: work() })).toBe(false);
  });

  it("the Office Console is for an office's coordinator only", () => {
    expect(isTourFor("office_console", { role: ROLES.ITSO, reviewAccess: work(true) })).toBe(true);
    expect(isTourFor("office_console", { role: ROLES.RDCO, reviewAccess: work(true) })).toBe(true);
    expect(isTourFor("office_console", { role: ROLES.ITSO, reviewAccess: work(false) })).toBe(false);
    expect(isTourFor("office_console", { role: ROLES.ADVISER, reviewAccess: work(true) })).toBe(false);
  });

  it("lists a coordinator all three, in Help's order, with their links", () => {
    expect(toursFor({ role: ROLES.ITSO, reviewAccess: work(true) }).map((t) => [t.key, t.href])).toEqual([
      ["reviews", "/review?tour=reviews"],
      // The Review workspace has no address of its own: Help finds a paper (IR-1396).
      ["review", "/review"],
      ["office_console", "/review/office?tour=office_console"],
    ]);
  });

  it.each([ROLES.ADVISER, ROLES.ITSO, ROLES.RDCO])("the Review workspace tour is for %s with review work (IR-1396)", (role) => {
    expect(isTourFor("review", { role, reviewAccess: work() })).toBe(true);
    expect(isTourFor("review", { role })).toBe(false);
    expect(tourOf("review")).toMatchObject({ page: "Review workspace", label: "Review workspace tour" });
  });
});
