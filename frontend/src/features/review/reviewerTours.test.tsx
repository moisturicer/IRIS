/**
 * The reviewers' tours (IR-1393): My Reviews for an Adviser, an office member
 * and an RDCO coordinator, and the Office Console for a coordinator. Each
 * starts on a first visit, says only what that reader has on screen, and is
 * marked seen under its own key. The hook's shared rules (one tour at a time,
 * Don't show tours again, returning to Help) are `usePageTour.test.tsx`'s.
 */
import { Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { useTourSession } from "@/features/onboarding/tourSession";
import { useAuthStore } from "@/store/auth.store";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { act, renderScreen, screen, userEvent } from "@/test/render";
import type { User } from "@/types/auth";
import type { MyReviewsRow, OfficeConsole } from "@/types/reviews";

import MyReviewsPage from "./MyReviewsPage";
import OfficeConsolePage from "./OfficeConsolePage";

const mine = vi.fn();
const office = vi.fn();
vi.mock("@/api/reviews", () => ({
  reviewsApi: { mine: (q: unknown) => mine(q), office: (o: unknown) => office(o) },
  seatsApi: {},
}));
vi.mock("@/api/accounts", () => ({
  accountsApi: { markTourSeen: vi.fn(), setToursOff: vi.fn() },
}));
const { accountsApi } = await import("@/api/accounts");

const ROW: MyReviewsRow = {
  key: "seat:1", kind: "seat", record: 7, title: "Smart Campus Energy Monitor",
  record_type_name: "Thesis / Research", authors: ["Maria Clara Santos"],
  unit: "College of Computer Studies", version: 1, opens: "review",
  party: "itso", party_label: "ITSO",
  seat: 1, assignment: 3, holder: 5, holder_name: "Ana Reyes",
  is_mine: true, routed_by: "Prof. Santos", routed_reason: "",
  submitted_by: null, waiting_since: "2026-10-01T00:00:00Z", waiting_days: 2,
  waiting_on: null, outcome: null, outcome_label: null, decided_at: null,
  can_claim: false, can_assign: false,
  due_at: null, original_due_at: null, is_overdue: false, clock_paused: false, overdue_days: null,
  clearance_strip: [],
};

const CONSOLE: OfficeConsole = {
  office: "itso", office_label: "ITSO",
  rows: [{
    key: "pool:4", kind: "pool", record: 8, title: "AI-Based Medical Imaging", assignment: 4,
    seat: null, reviewer: null, reviewer_name: null, seat_state: null, seat_state_label: null,
    opened_at: null, due_at: null, original_due_at: null, is_overdue: false, clock_paused: false,
    can_extend: true, clearance_strip: [], authors_line: "Alan Turing · v1",
    status: { kind: "unassigned", text: "Unassigned" }, actions: ["assign", "extend"],
  }],
  load: [{ reviewer: 5, name: "Maria Reyes", open_count: 1, overdue: 1 }],
} as unknown as OfficeConsole;

function signIn(role: string, offices: string[], coordinator = false, toursOff = false) {
  useAuthStore.setState({
    user: {
      id: 5, email: "reader@cit.edu", first_name: "Ana", middle_initial: "", last_name: "Reyes",
      role: 3, role_name: role, is_staff: false, is_superuser: false, is_verified: true,
      is_locked: false, consent_given: true, date_joined: "2026-01-01", college_name: "",
      department_name: "", course_name: "",
      review_access: { my_reviews: true, offices, is_coordinator: coordinator },
      tours_seen: [], tours_off: toursOff,
    } as unknown as User,
  });
}

/** Every step's title, walking the tour to its end with Next and Done. */
async function walk(name: string): Promise<string[]> {
  const card = await screen.findByRole("dialog", { name });
  const titles: string[] = [];
  for (;;) {
    titles.push(card.querySelector("h2")?.textContent ?? "");
    const next = screen.queryByRole("button", { name: "Next" });
    if (!next) break;
    await userEvent.click(next);
  }
  await userEvent.click(screen.getByRole("button", { name: "Done" }));
  return titles;
}

const myReviews = () => renderScreen(
  <Routes><Route path="/review" element={<MyReviewsPage />} /></Routes>, { route: "/review" },
);
const officeConsole = () => renderScreen(
  <Routes><Route path="/review/office" element={<OfficeConsolePage />} /></Routes>, { route: "/review/office" },
);

beforeEach(() => {
  useTourSession.getState().reset();
  mine.mockResolvedValue({ data: { rows: [ROW], counts: { to_review: 1, in_review: 0, done: 0 }, outcome_counts: { all: 0 }, next: null } });
  office.mockResolvedValue({ data: CONSOLE });
  vi.mocked(accountsApi.markTourSeen).mockImplementation(async (key: string) => ({ data: { tours_seen: [key] } }) as never);
});

afterEach(() => {
  vi.clearAllMocks();
  useAuthStore.setState({ user: null });
});

describe("My Reviews' tour", () => {
  it("walks an Adviser through their reviews, with nothing of an office's, and marks it seen", async () => {
    signIn("Adviser", []);
    myReviews();
    const titles = await walk("My Reviews tour");
    expect(titles).toEqual(["Your reviews", "Each paper", "Sort and filter"]);
    expect(accountsApi.markTourSeen).toHaveBeenCalledWith("reviews");
  });

  it("tells an office member how a paper offered to the office is taken on", async () => {
    signIn("ITSO", ["itso"]);
    myReviews();
    const card = await screen.findByRole("dialog", { name: "My Reviews tour" });
    expect(card).toHaveTextContent(/routed to ITSO/);
    await userEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(card).toHaveTextContent(/Claim/);
    expect(card).not.toHaveTextContent(/Assign/);
    await expectNoBlockingA11yViolations(document.body);
  });

  it("shows an RDCO coordinator the office's reviews and the Office console too", async () => {
    signIn("RDCO", ["rdco"], true);
    myReviews();
    const titles = await walk("My Reviews tour");
    expect(titles).toEqual(["Your reviews", "Each paper", "Sort and filter", "Mine or the office's", "Office console"]);
  });

  it("ends by saying where to take it again", async () => {
    signIn("Adviser", []);
    myReviews();
    const card = await screen.findByRole("dialog", { name: "My Reviews tour" });
    await userEvent.click(screen.getByRole("button", { name: "Next" }));
    await userEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(card).toHaveTextContent(/Settings › Help lists every tour/);
  });

  it("does not start while tours are turned off", async () => {
    signIn("Adviser", [], false, true);
    myReviews();
    await screen.findByRole("tablist", { name: "My Reviews" });
    await act(async () => {});
    expect(screen.queryByRole("dialog", { name: "My Reviews tour" })).not.toBeInTheDocument();
  });
});

describe("the Office Console's tour", () => {
  it("walks a coordinator through the workload, the open reviews and what they can do", async () => {
    signIn("ITSO", ["itso"], true);
    officeConsole();
    const titles = await walk("Office Console tour");
    expect(titles).toEqual(["Workload", "Open reviews", "What you can do"]);
    expect(accountsApi.markTourSeen).toHaveBeenCalledWith("office_console");
  });

  it("is not a plain member's", async () => {
    signIn("ITSO", ["itso"], false);
    officeConsole();
    await act(async () => {});
    await act(async () => {});
    expect(screen.queryByRole("dialog", { name: "Office Console tour" })).not.toBeInTheDocument();
  });
});
