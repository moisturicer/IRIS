/**
 * The System Admin's tours (IR-1394): Users, Retention and Audit Log. Each
 * starts on a first visit, says only what is on screen, ends by saying where
 * to take it again and is marked seen under its own key. The hook's shared
 * rules (one tour at a time, Don't show tours again, returning to Help) are
 * `usePageTour.test.tsx`'s.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { useTourSession } from "@/features/onboarding/tourSession";
import { ROLES, type RoleName } from "@/lib/constants";
import { useAuthStore } from "@/store/auth.store";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { makeUser } from "@/test/authFixtures";
import { act, renderScreen, screen, userEvent } from "@/test/render";

import UserListPage from "@/features/accounts/UserListPage";
import AuditLogPage from "@/features/audit/AuditLogPage";
import RetentionPage from "./RetentionPage";

const userList = vi.fn();
const getSetting = vi.fn();
const auditList = vi.fn();
vi.mock("@/api/accounts", () => ({
  accountsApi: {
    userList: (p: unknown) => userList(p),
    getSetting: (...a: unknown[]) => getSetting(...a),
    markTourSeen: vi.fn(),
    setToursOff: vi.fn(),
  },
}));
vi.mock("@/api/audit", () => ({
  auditApi: { list: (...a: unknown[]) => auditList(...a), eventTypes: vi.fn().mockResolvedValue({ data: [] }), exportCsv: vi.fn() },
}));
const { accountsApi } = await import("@/api/accounts");

const MEMBER = {
  id: 2, email: "itso@cit.edu", first_name: "Ida", last_name: "Tso", role_name: "ITSO",
  is_active: true, is_locked: false, is_verified: true, is_office_coordinator: false, date_joined: "2026-01-01",
};

function signIn(role: RoleName = ROLES.SYSTEM_ADMIN, toursOff = false) {
  useAuthStore.setState({
    user: { ...makeUser({ role_name: role }), id: 99, tours_seen: [], tours_off: toursOff },
    isAuthenticated: true,
  });
}

/** Every step's title, walking the tour to its end with Next and Done. */
async function walk(name: string): Promise<string[]> {
  const card = await screen.findByRole("dialog", { name });
  const titles: string[] = [];
  for (;;) {
    titles.push(card.querySelector("h2")?.textContent ?? "");
    const next = screen.queryByRole("button", { name: "Next" });
    if (!next) {
      expect(card).toHaveTextContent(/Settings › Help lists every tour/);
      break;
    }
    await userEvent.click(next);
  }
  await userEvent.click(screen.getByRole("button", { name: "Done" }));
  return titles;
}

beforeEach(() => {
  useTourSession.getState().reset();
  userList.mockResolvedValue({ data: { count: 1, results: [MEMBER] } });
  getSetting.mockResolvedValue({ data: { key: "retention.download_notes_days", value: "", updated_by: null, updated_at: null } });
  auditList.mockResolvedValue({ data: { count: 0, results: [] } });
  vi.mocked(accountsApi.markTourSeen).mockImplementation(async (key: string) => ({ data: { tours_seen: [key] } }) as never);
});

afterEach(() => {
  vi.clearAllMocks();
  useAuthStore.setState({ user: null });
});

describe("the Users tour", () => {
  it("walks the System Admin through finding someone, the list and each row's actions", async () => {
    signIn();
    renderScreen(<UserListPage />, { route: "/admin/users" });
    expect(await walk("Users tour")).toEqual(["Find someone", "Every account", "What you can do"]);
    expect(accountsApi.markTourSeen).toHaveBeenCalledWith("admin_users");
  });

  it("leaves out the row actions when no one is listed", async () => {
    signIn();
    userList.mockResolvedValue({ data: { count: 0, results: [] } });
    renderScreen(<UserListPage />, { route: "/admin/users" });
    expect(await walk("Users tour")).toEqual(["Find someone", "Every account"]);
  });

  it("is not RDCO's, which opens the same page", async () => {
    signIn(ROLES.RDCO);
    renderScreen(<UserListPage />, { route: "/rdco/users" });
    await screen.findByRole("row", { name: /itso@cit.edu/ });
    await act(async () => {});
    expect(screen.queryByRole("dialog", { name: "Users tour" })).not.toBeInTheDocument();
  });

  it("does not start while tours are turned off", async () => {
    signIn(ROLES.SYSTEM_ADMIN, true);
    renderScreen(<UserListPage />, { route: "/admin/users" });
    await screen.findByRole("row", { name: /itso@cit.edu/ });
    await act(async () => {});
    expect(screen.queryByRole("dialog", { name: "Users tour" })).not.toBeInTheDocument();
  });
});

describe("the Retention tour", () => {
  it("says a blank period erases nothing, then what each kind of data shows", async () => {
    signIn();
    renderScreen(<RetentionPage />, { route: "/admin/retention" });
    const card = await screen.findByRole("dialog", { name: "Retention tour" });
    expect(card).toHaveTextContent(/data protection officer/);
    await expectNoBlockingA11yViolations(document.body);
    expect(await walk("Retention tour")).toEqual(["A blank period erases nothing", "Each kind of data"]);
    expect(accountsApi.markTourSeen).toHaveBeenCalledWith("retention");
  });
});

describe("the Audit Log tour", () => {
  it("walks the System Admin through the filters and the events", async () => {
    signIn();
    renderScreen(<AuditLogPage />, { route: "/admin/audit" });
    const titles = await walk("Audit Log tour");
    expect(titles).toEqual(["Filter the log", "Events"]);
    expect(accountsApi.markTourSeen).toHaveBeenCalledWith("audit");
  });
});
