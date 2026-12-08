/**
 * A tour for another role (IR-1392), with a stand-in Adviser tour added to
 * the table: the hook starts it for its role alone, and Help lists each role
 * its own tours only (IR-1385 AC 2). The real reviewers' tours are tested in
 * `features/review/reviewerTours.test.tsx` (IR-1393).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { TourStep } from "@/components/tour/types";
import { HelpGuide } from "@/features/help/HelpGuide";
import { ROLES, type RoleName } from "@/lib/constants";
import { useAuthStore } from "@/store/auth.store";
import { makeUser } from "@/test/authFixtures";
import { act, renderScreen, screen, userEvent, waitFor, within } from "@/test/render";

import { useTourSession } from "./tourSession";
import { usePageTour } from "./usePageTour";

vi.mock("./tourPages", async (importOriginal) => {
  const real = await importOriginal<typeof import("./tourPages")>();
  // A stand-in Adviser tour, on top of the real table and its real rules.
  const extra = { key: "setup", page: "Stand-in", label: "Stand-in tour", href: "/stand-in?tour=setup", roles: ["Adviser"] } as unknown as (typeof real.PAGE_TOURS)[number];
  type Reader = Parameters<typeof real.toursFor>[0];
  const forExtra = (reader: Reader) => reader.role != null && extra.roles.includes(reader.role);
  return {
    ...real,
    PAGE_TOURS: [...real.PAGE_TOURS, extra],
    tourOf: (key: string) => (key === extra.key ? extra : real.tourOf(key as never)),
    toursFor: (reader: Reader) => [...real.toursFor(reader), ...(forExtra(reader) ? [extra] : [])],
    isTourFor: (key: string, reader: Reader) => (key === extra.key ? forExtra(reader) : real.isTourFor(key as never, reader)),
  };
});

vi.mock("@/api/accounts", () => ({
  accountsApi: { markTourSeen: vi.fn(), setToursOff: vi.fn() },
}));
const { accountsApi } = await import("@/api/accounts");

const STEPS: TourStep[] = [{ id: "queue", target: "stand-in-queue", title: "Your queue", body: "Papers waiting on you." }];

function Reviews() {
  const tour = usePageTour("setup", { ready: true, steps: STEPS });
  return (
    <>
      <main id="main-content" tabIndex={-1}><div id="stand-in-queue">Queue</div></main>
      {tour}
    </>
  );
}

function signIn(role: RoleName) {
  useAuthStore.setState({ user: { ...makeUser({ role_name: role }), tours_off: false, tours_seen: [] } });
}

beforeEach(() => {
  useTourSession.getState().reset();
  vi.mocked(accountsApi.markTourSeen).mockImplementation(async (key: string) => ({ data: { tours_seen: [key] } }) as never);
});

afterEach(() => {
  vi.clearAllMocks();
  useAuthStore.setState({ user: null });
});

describe("a tour for another role", () => {
  it("starts on an Adviser's first visit and is marked seen", async () => {
    signIn(ROLES.ADVISER);
    renderScreen(<Reviews />);
    await screen.findByRole("dialog", { name: "Stand-in tour" });
    await userEvent.click(screen.getByRole("button", { name: "Done" }));
    expect(accountsApi.markTourSeen).toHaveBeenCalledWith("setup");
  });

  it.each([ROLES.STUDENT, ROLES.RDCO, ROLES.SYSTEM_ADMIN])("never starts for %s, even when asked", async (role) => {
    signIn(role);
    renderScreen(<Reviews />, { route: "/stand-in?tour=setup" });
    await act(async () => {});
    expect(screen.queryByRole("dialog", { name: "Stand-in tour" })).not.toBeInTheDocument();
  });
});

describe("Help's Guided tours, per role", () => {
  const section = () => screen.queryByRole("region", { name: "Guided tours" });

  it("lists an Adviser its own tours, none of a Student's", async () => {
    signIn(ROLES.ADVISER);
    renderScreen(<HelpGuide />, { route: "/settings?tab=help" });
    const tours = await waitFor(() => section()!);
    const links = within(tours).getAllByRole("link", { name: /^Take the tour/ }).map((l) => l.getAttribute("href"));
    expect(links).toContain("/stand-in?tour=setup");
    expect(links).not.toContain("/?tour=discover");
  });

  it("lists a Student no Adviser tour", () => {
    signIn(ROLES.STUDENT);
    renderScreen(<HelpGuide />, { route: "/settings?tab=help" });
    expect(within(section()!).queryByRole("link", { name: "Take the tour of Stand-in" })).not.toBeInTheDocument();
  });

  it("is not shown to a role with no tour", () => {
    signIn(ROLES.KTTO);
    renderScreen(<HelpGuide />, { route: "/settings?tab=help" });
    expect(section()).not.toBeInTheDocument();
  });
});
