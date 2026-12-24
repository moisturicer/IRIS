/**
 * The sidebar (IR-413, spec §4.1-§4.2).
 *
 * One short list, My Reviews only for a user with review work, RDCO's
 * Administration group, and an account menu holding Profile, Settings, Help
 * and Sign out. Below `md` it is a drawer that is out of the tab order while
 * closed, takes focus when opened, and closes on Escape.
 *
 * Every query goes through the accessible tree, by role and accessible name.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, RouterProvider } from "react-router-dom";

import { makeUser } from "@/test/authFixtures";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { profileApi } from "@/api/profile";
import { ROLES, type RoleName } from "@/lib/constants";
import { useAuthStore } from "@/store/auth.store";
import { useUIStore } from "@/store/ui.store";
import { useUniLinkStore } from "@/store/unilink.store";
import { ReviewAccessRoute } from "@/components/auth/ReviewAccessRoute";

import { queueCountsChanged } from "@/lib/queueCounts";
import { pathFor } from "@/lib/access";

import { AppShell } from "./AppShell";

vi.mock("@/api/client", () => ({ apiClient: { get: vi.fn() } }));
vi.mock("@/api/notifications", () => ({ notificationsApi: { list: vi.fn() } }));
vi.mock("@/api/auth", () => ({ authApi: { logout: vi.fn() } }));
vi.mock("@/router/lazyScreens", () => ({ preloadScreen: vi.fn(() => Promise.resolve()) }));
const { preloadScreen } = await import("@/router/lazyScreens");

const { apiClient } = await import("@/api/client");
const { notificationsApi } = await import("@/api/notifications");
const { authApi } = await import("@/api/auth");
const initialTheme = document.documentElement.getAttribute("data-theme");

function signIn(role: RoleName, myReviews?: boolean, coordinator = false) {
  useAuthStore.setState({
    user: makeUser({
      role_name: role,
      first_name: "Ana",
      last_name: "Adviser",
      email: "adviser@cit.edu",
      review_access: myReviews == null
        ? undefined
        : { my_reviews: myReviews, offices: coordinator ? ["itso"] : [], is_coordinator: coordinator },
    }),
    isAuthenticated: true,
  });
}

function renderAt(path: string) {
  const router = createMemoryRouter(
    [
      {
        element: <AppShell />,
        children: [
          { path: "/", element: <h1>Discover</h1> },
          { path: "/records/mine", element: <h1>My Library</h1> },
          { path: "/profile", element: <h1>Profile</h1> },
          { path: "/settings", element: <h1>Settings</h1> },
          { path: "/help", element: <h1>Help</h1> },
          { path: "/rdco/analytics", element: <h1>Workflow analytics</h1> },
          {
            element: <ReviewAccessRoute />,
            children: [
              { path: "/review", element: <h1>My Reviews</h1> },
              { path: "/review/office", element: <h1>Office console</h1> },
            ],
          },
        ],
      },
    ],
    { initialEntries: [path] },
  );
  return render(<RouterProvider router={router} />);
}

/** Pretend the window is phone-width, where the sidebar is a drawer. */
function atPhoneWidth() {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: query.includes("max-width: 767"),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
}

/**
 * Pretend the window is `px` wide: a media query matches when every
 * min-width / max-width it names holds (IR-1086).
 */
function atWidth(initial: number) {
  let px = initial;
  const watchers = new Set<{ query: string; notify: (matches: boolean) => void }>();
  const matchesAt = (query: string) => {
    const min = /min-width:\s*([\d.]+)px/.exec(query);
    const max = /max-width:\s*([\d.]+)px/.exec(query);
    return (!min || px >= Number(min[1])) && (!max || px <= Number(max[1]));
  };
  vi.stubGlobal("matchMedia", (query: string) => ({
    get matches() { return matchesAt(query); },
    media: query,
    addEventListener: (_: string, notify: (event: { matches: boolean }) => void) =>
      watchers.add({ query, notify: (matches) => notify({ matches }) }),
    removeEventListener: () => {},
  }));
  /** Resize the window, telling every query that now matches or stops matching. */
  return (next: number) => {
    px = next;
    act(() => watchers.forEach((w) => w.notify(matchesAt(w.query))));
  };
}

const mainLinks = () =>
  within(screen.getByRole("navigation", { name: "Main" }))
    .getAllByRole("link")
    .map((link) => link.textContent?.trim());

beforeEach(() => {
  vi.mocked(apiClient.get).mockResolvedValue({ data: { count: 0, results: [] } } as never);
  vi.mocked(notificationsApi.list).mockResolvedValue({ data: { results: [] } } as never);
  vi.mocked(authApi.logout).mockResolvedValue({} as never);
  useUIStore.setState({ sidebarOpen: false, sidebarCollapsed: false });
  // Off, as shipped; `router/unilinkSwitch.test.tsx` covers it on (IR-1458).
  useUniLinkStore.setState({ availability: "off" });
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.clearAllMocks();
  if (initialTheme === null) document.documentElement.removeAttribute("data-theme");
  else document.documentElement.setAttribute("data-theme", initialTheme);
});

describe("the sidebar's list", () => {
  it("is one short list with no section headings for a Student", async () => {
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(mainLinks()).toEqual(["Discover", "Ask IRIS", "My Library", "Notifications", "Calls & Conferences", "Guidelines"]);
    expect(screen.queryByText("Research Exploration")).not.toBeInTheDocument();
    expect(screen.queryByText("Tools")).not.toBeInTheDocument();
  });

  it("marks the page you are on", async () => {
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const nav = screen.getByRole("navigation", { name: "Main" });
    expect(within(nav).getByRole("link", { name: "My Library" })).toHaveAttribute("aria-current", "page");
    expect(within(nav).getByRole("link", { name: "Discover" })).not.toHaveAttribute("aria-current");
  });

  // IR-1248: screens load on demand, so a link starts its screen's download
  // when it is pointed at or focused, before the click.
  it("prefetches a link's screen on hover and on focus (IR-1248)", async () => {
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");
    await screen.findByRole("heading", { name: "My Library" });
    vi.mocked(preloadScreen).mockClear();
    const nav = screen.getByRole("navigation", { name: "Main" });

    await userEvent.hover(within(nav).getByRole("link", { name: "Calls & Conferences" }));
    expect(preloadScreen).toHaveBeenCalledWith("/opportunities");

    act(() => within(nav).getByRole("link", { name: "Guidelines" }).focus());
    expect(preloadScreen).toHaveBeenCalledWith("/guidelines");
  });

  // IR-1337: an office member's My Reviews is in a group named for the office,
  // not the main list.
  it("shows My Reviews to an office member with review work, under the office's name", async () => {
    signIn(ROLES.ITSO, true);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const office = screen.getByRole("list", { name: "ITSO" });
    expect(within(office).getByRole("link", { name: "My Reviews" })).toHaveAttribute("href", "/review");
  });

  it("puts an Adviser's My Reviews and My Templates under Adviser (IR-1337)", async () => {
    signIn(ROLES.ADVISER, true);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const adviser = screen.getByRole("list", { name: "Adviser" });
    expect(within(adviser).getAllByRole("link").map((l) => l.textContent?.trim())).toEqual(["My Reviews", "My Templates"]);
  });

  it("leaves a student's sidebar with no role group (IR-1337)", async () => {
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(screen.getAllByRole("list").filter((list) => list.hasAttribute("aria-labelledby"))).toEqual([]);
  });

  it("hides My Reviews from an Adviser with no review work", async () => {
    signIn(ROLES.ADVISER, false);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(mainLinks()).not.toContain("My Reviews");
  });

  const queues = (counts: { download_requests?: number; delete_requests?: number; role_change_requests?: number; reported_comments?: number }) =>
    vi.mocked(apiClient.get).mockImplementation(((url: string) =>
      url === "/dashboard/queue-counts/"
        ? Promise.resolve({ data: counts })
        : Promise.resolve({ data: {} })) as never);

  it("names RDCO's group and counts what waits in each of its queues", async () => {
    queues({ role_change_requests: 3, download_requests: 2, delete_requests: 1 });
    signIn(ROLES.RDCO, true);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const admin = screen.getByRole("list", { name: "RDCO" });
    // My Reviews leads RDCO's group since IR-1337 (changed deliberately: it was Import Records).
    expect(within(admin).getAllByRole("link").map((l) => l.textContent?.trim())[0]).toMatch(/^My Reviews/);
    expect(await within(admin).findByRole("link", { name: "Role Requests, 3 pending" })).toHaveAttribute("href", "/rdco/role-requests");
    expect(within(admin).getByRole("link", { name: "Users" })).toHaveAttribute("href", "/rdco/users");
    expect(within(admin).getByRole("link", { name: "Download Requests, 2 pending" })).toHaveAttribute("href", "/rdco/download-requests");
    expect(within(admin).getByRole("link", { name: "Delete Requests, 1 pending" })).toHaveAttribute("href", "/rdco/delete-requests");
    expect(screen.queryByRole("link", { name: "Audit Log" })).not.toBeInTheDocument();
  });

  // IR-693: the Reported comments queue RDCO shares with the System Admin.
  it("counts the reported comments beside RDCO's queue link", async () => {
    queues({ role_change_requests: 0, download_requests: 0, delete_requests: 0, reported_comments: 4 });
    signIn(ROLES.RDCO, true);
    renderAt("/records/mine");

    const admin = await screen.findByRole("list", { name: "RDCO" });
    expect(await within(admin).findByRole("link", { name: "Reported Comments, 4 pending" }))
      .toHaveAttribute("href", "/moderation/comments");
  });

  it("gives the System Admin the same page and count, in its own section", async () => {
    queues({ reported_comments: 2 });
    signIn(ROLES.SYSTEM_ADMIN, true);
    renderAt("/records/mine");

    const admin = await screen.findByRole("list", { name: "Administration" });
    expect(await within(admin).findByRole("link", { name: "Reported Comments, 2 pending" }))
      .toHaveAttribute("href", "/moderation/comments");
  });

  it("shows no count at zero", async () => {
    queues({ role_change_requests: 0, download_requests: 0, delete_requests: 0 });
    signIn(ROLES.RDCO, true);
    renderAt("/records/mine");

    const admin = await screen.findByRole("list", { name: "RDCO" });
    await vi.waitFor(() => expect(apiClient.get).toHaveBeenCalledWith("/dashboard/queue-counts/"));
    expect(within(admin).getByRole("link", { name: "Download Requests" })).toBeInTheDocument();
    expect(within(admin).getByRole("link", { name: "Delete Requests" })).toBeInTheDocument();
  });

  it("shows no count, not a stale one, when the read fails", async () => {
    vi.mocked(apiClient.get).mockRejectedValue(new Error("down"));
    signIn(ROLES.RDCO, true);
    renderAt("/records/mine");

    const admin = await screen.findByRole("list", { name: "RDCO" });
    await vi.waitFor(() => expect(apiClient.get).toHaveBeenCalledWith("/dashboard/queue-counts/"));
    expect(within(admin).getByRole("link", { name: "Download Requests" })).toBeInTheDocument();
  });

  it("reads the counts again when a decision is made, without a reload", async () => {
    queues({ role_change_requests: 0, download_requests: 2, delete_requests: 1 });
    signIn(ROLES.RDCO, true);
    renderAt("/records/mine");
    const admin = await screen.findByRole("list", { name: "RDCO" });
    expect(await within(admin).findByRole("link", { name: "Download Requests, 2 pending" })).toBeInTheDocument();

    queues({ role_change_requests: 0, download_requests: 1, delete_requests: 1 });
    act(() => { queueCountsChanged(); });
    expect(await within(admin).findByRole("link", { name: "Download Requests, 1 pending" })).toBeInTheDocument();
  });

  // The System Admin asks since IR-693: it shares the Reported comments queue.
  it.each([ROLES.STUDENT, ROLES.ITSO])("never asks %s for the queue counts", async (role) => {
    signIn(role, true);
    renderAt("/records/mine");

    await screen.findByRole("navigation", { name: "Main" });
    expect(apiClient.get).not.toHaveBeenCalledWith("/dashboard/queue-counts/");
  });

  it.each([false, true])("gives the System Admin only its administration and catalogue links (collapsed: %s)", async (collapsed) => {
    useUIStore.setState({ sidebarCollapsed: collapsed });
    signIn(ROLES.SYSTEM_ADMIN, true);
    const { container } = renderAt("/");

    await screen.findByRole("heading", { name: "Discover" });
    const nav = screen.getByRole("navigation", { name: "Main" });
    // IR-693 adds Reported comments, after Account Deletions; IR-972 moves the Notice onto RDCO's Setup.
    // IR-974: no Guidelines link for the System Admin (ADR-063 amendment 2026-11-19).
    expect(within(nav).getAllByRole("link").map((link) => link.textContent?.trim()))
      .toEqual(["Discover", "Notifications", "Users", "Audit Log", "Account Deletions", "Reported Comments", "Retention", "Research Performance"]);
    const admin = within(nav).getByRole("list", { name: "Administration" });
    expect(within(admin).getByRole("link", { name: "Users" })).toHaveAttribute("href", "/admin/users");
    expect(within(admin).getByRole("link", { name: "Audit Log" })).toHaveAttribute("href", "/admin/audit");
    // IR-788 adds the account deletion queue to the System Admin's section.
    expect(within(admin).getByRole("link", { name: "Account Deletions" }))
      .toHaveAttribute("href", "/admin/account-deletion-requests");
    // IR-795 adds the retention periods.
    expect(within(admin).getByRole("link", { name: "Retention" })).toHaveAttribute("href", "/admin/retention");
    // IR-1388 adds research performance by college and department.
    expect(within(admin).getByRole("link", { name: "Research Performance" }))
      .toHaveAttribute("href", "/admin/research-performance");
    // IR-972: the Notices page became Setup's (RDCO's); the System Admin reads
    // publications in the Audit Log.
    expect(within(admin).queryByRole("link", { name: "Notices" })).not.toBeInTheDocument();
    expect(within(nav).queryByRole("list", { name: "RDCO" })).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("keeps every link named on the collapsed rail", async () => {
    useUIStore.setState({ sidebarCollapsed: true });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(mainLinks()).toEqual(["Discover", "Ask IRIS", "My Library", "Notifications", "Calls & Conferences", "Guidelines"]);
    // jsdom applies no CSS, so the names above would be there whether the
    // labels were `md:sr-only` or `md:hidden`. The class is what keeps them
    // in the accessibility tree on the rail, so it is what is checked.
    const nav = screen.getByRole("navigation", { name: "Main" });
    for (const label of within(nav).getAllByText(/^(Discover|Ask IRIS|My Library|Calls & Conferences)$/)) {
      expect(label).toHaveClass("md:sr-only");
      expect(label).not.toHaveClass("md:hidden");
    }
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toBeInTheDocument();
  });

  // Audit VIS-08 (IR-1098): Ask IRIS's nav icon was a brain while its mark
  // everywhere else is the speech bubble. The glyph is decorative, so there is
  // no accessible way to ask which it is; the markup is what is checked.
  it("draws Ask IRIS with its own brand glyph, not a font icon", async () => {
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const ask = within(screen.getByRole("navigation", { name: "Main" })).getByRole("link", { name: "Ask IRIS" });
    expect(ask.querySelector("svg[aria-hidden]")).not.toBeNull();
    expect(ask.querySelector("i")).toBeNull();
  });

  it("collapses and expands from its own sidebar button, which says which it will do", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const collapse = screen.getByRole("button", { name: "Collapse sidebar" });
    expect(collapse).toHaveAttribute("aria-expanded", "true");
    expect(collapse).toHaveAttribute("aria-controls", "app-sidebar");

    await user.click(collapse);
    expect(useUIStore.getState().sidebarCollapsed).toBe(true);
    const expand = screen.getByRole("button", { name: "Expand sidebar" });
    expect(expand).toHaveAttribute("aria-expanded", "false");

    await user.click(expand);
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);
    expect(screen.queryByText("Collapse")).not.toBeInTheDocument();
  });

  // IR-1260: on the rail the mark is the expand button, drawn as the logo
  // until it is hovered or focused, when the sidebar icon shows in its place.
  it("makes the rail's IRIS mark the one expand button, showing the sidebar icon on hover and focus", async () => {
    const user = userEvent.setup();
    useUIStore.setState({ sidebarCollapsed: true });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const sidebar = within(screen.getByRole("complementary", { name: "Sidebar" }));
    expect(sidebar.queryByRole("link", { name: "IRIS home" })).not.toBeInTheDocument();
    const [expand, ...others] = sidebar.getAllByRole("button", { name: "Expand sidebar" });
    expect(others).toHaveLength(0);
    expect(expand).toBe(sidebar.getAllByRole("button")[0]);
    // jsdom applies no CSS: the swap is two drawings, one shown by each class.
    const [mark, icon] = Array.from(expand.children);
    expect(mark).toHaveClass("group-hover:opacity-0", "group-focus-visible:opacity-0");
    expect(icon).toHaveClass("opacity-0", "group-hover:opacity-100", "group-focus-visible:opacity-100");
    expect(icon.querySelector("svg[aria-hidden]")).not.toBeNull();

    await user.click(expand);
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);
    expect(sidebar.getByRole("link", { name: "IRIS home" })).toBeInTheDocument();
  });

  // IR-1260: the mark was the toggle, and nothing said it could be pressed.
  it("makes the full sidebar's IRIS mark a link home, not a toggle", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const sidebar = within(screen.getByRole("complementary", { name: "Sidebar" }));
    const mark = sidebar.getByRole("link", { name: "IRIS home" });
    expect(sidebar.queryByRole("button", { name: /IRIS/ })).not.toBeInTheDocument();

    await user.click(mark);
    expect(await screen.findByRole("heading", { name: "Discover" })).toBeInTheDocument();
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);
  });

  it("says what IRIS stands for under the wordmark (IR-1360)", async () => {
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const sidebar = within(screen.getByRole("complementary", { name: "Sidebar" }));
    expect(sidebar.getByText("Intelligent Research and IP System")).toBeInTheDocument();
  });

  it("sends the mark where signing in lands", async () => {
    signIn(ROLES.SYSTEM_ADMIN);
    renderAt("/profile");

    await screen.findByRole("heading", { name: "Profile" });
    const sidebar = within(screen.getByRole("complementary", { name: "Sidebar" }));
    expect(sidebar.getByRole("link", { name: "IRIS home" })).toHaveAttribute("href", pathFor("adminUsers"));
  });

  it("shows the sidebar button's key in its tooltip", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    await user.hover(screen.getByRole("button", { name: "Collapse sidebar" }));
    const tip = await screen.findByRole("tooltip");
    expect(tip).toHaveTextContent("Collapse sidebar");
    expect(within(tip).getByText("[")).toBeInTheDocument();
  });

  it("collapses and expands on [ outside a field, and not while typing or in a dialog", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    // user-event reads `[` as the start of a key name; `[[` is the character.
    await user.keyboard("[[");
    expect(useUIStore.getState().sidebarCollapsed).toBe(true);
    await user.keyboard("[[");
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);

    const field = document.body.appendChild(document.createElement("input"));
    field.setAttribute("aria-label", "Search");
    await user.click(field);
    await user.keyboard("[[");
    expect(field).toHaveValue("[");
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);
    field.remove();

    const dialog = document.body.appendChild(document.createElement("div"));
    dialog.setAttribute("role", "dialog");
    const inDialog = dialog.appendChild(document.createElement("button"));
    inDialog.textContent = "Cite";
    inDialog.focus();
    await user.keyboard("[[");
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);
    dialog.remove();

    await user.keyboard("{Control>}[[{/Control}");
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);
  });

  it("has no serious or critical accessibility violations", async () => {
    signIn(ROLES.RDCO, true);
    const { container } = renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    await expectNoBlockingA11yViolations(container);
  });
});

/** `/dashboard/stats/` says this many of the user's records wait on them. */
function waitingOnYou(needsActionMine: number) {
  vi.mocked(apiClient.get).mockImplementation(((url: string) =>
    Promise.resolve({
      data: url === "/dashboard/stats/"
        ? { needs_action_mine: needsActionMine }
        : { count: 0, results: [] },
    })) as never);
}

/** `/dashboard/stats/` says this many reviews wait on the user (IR-1208). */
function reviewsWaiting(count: number) {
  vi.mocked(apiClient.get).mockImplementation(((url: string) =>
    Promise.resolve({
      data: url === "/dashboard/stats/"
        ? { needs_action_mine: 0, reviews_waiting_mine: count }
        : { count: 0, results: [] },
    })) as never);
}

describe("the My Reviews count (IR-1208)", () => {
  it("shows an Adviser how many reviews wait on them, and says so to a screen reader", async () => {
    reviewsWaiting(1);
    signIn(ROLES.ADVISER, true);
    renderAt("/");

    await screen.findByRole("heading", { name: "Discover" });
    const nav = screen.getByRole("navigation", { name: "Main" });
    const link = await within(nav).findByRole("link", { name: "My Reviews, 1 pending" });
    expect(link).toHaveAttribute("href", "/review");
  });

  it("caps the number shown at 9+, while the screen reader hears the real count", async () => {
    reviewsWaiting(12);
    signIn(ROLES.ADVISER, true);
    renderAt("/");

    const nav = screen.getByRole("navigation", { name: "Main" });
    const link = await within(nav).findByRole("link", { name: "My Reviews, 12 pending" });
    expect(within(link).getByText("9+")).toBeInTheDocument();
  });

  it("shows no count when nothing waits", async () => {
    reviewsWaiting(0);
    signIn(ROLES.ADVISER, true);
    renderAt("/");

    await screen.findByRole("heading", { name: "Discover" });
    await vi.waitFor(() => expect(apiClient.get).toHaveBeenCalledWith("/dashboard/stats/"));
    const nav = screen.getByRole("navigation", { name: "Main" });
    expect(within(nav).getByRole("link", { name: "My Reviews" })).toBeInTheDocument();
  });
});

describe("the My Library count (IR-1310; a dot until then, IR-534 B2)", () => {
  it("shows how many records wait on you, and says so to a screen reader", async () => {
    waitingOnYou(2);
    signIn(ROLES.STUDENT);
    renderAt("/");

    await screen.findByRole("heading", { name: "Discover" });
    const nav = screen.getByRole("navigation", { name: "Main" });
    const link = await within(nav).findByRole("link", { name: "My Library, 2 waiting on you" });
    expect(within(link).getByText("2")).toBeInTheDocument();
  });

  it("caps the number shown at 9+, while the screen reader hears the real count", async () => {
    waitingOnYou(14);
    signIn(ROLES.STUDENT);
    renderAt("/");

    const nav = screen.getByRole("navigation", { name: "Main" });
    const link = await within(nav).findByRole("link", { name: "My Library, 14 waiting on you" });
    expect(within(link).getByText("9+")).toBeInTheDocument();
  });

  it("is absent when nothing waits on you", async () => {
    waitingOnYou(0);
    signIn(ROLES.ADVISER, true);
    renderAt("/");

    await screen.findByRole("heading", { name: "Discover" });
    await vi.waitFor(() => expect(apiClient.get).toHaveBeenCalledWith("/dashboard/stats/"));
    const nav = screen.getByRole("navigation", { name: "Main" });
    expect(within(nav).getByRole("link", { name: "My Library" })).toBeInTheDocument();
  });

  it("shows no count, not a stale one, when the read fails", async () => {
    vi.mocked(apiClient.get).mockRejectedValue(new Error("down"));
    signIn(ROLES.STUDENT);
    renderAt("/");

    await screen.findByRole("heading", { name: "Discover" });
    await vi.waitFor(() => expect(apiClient.get).toHaveBeenCalledWith("/dashboard/stats/"));
    const nav = screen.getByRole("navigation", { name: "Main" });
    expect(within(nav).getByRole("link", { name: "My Library" })).toBeInTheDocument();
  });

  it("stays named with the count on the collapsed rail", async () => {
    useUIStore.setState({ sidebarCollapsed: true });
    waitingOnYou(1);
    signIn(ROLES.STUDENT);
    renderAt("/");

    await screen.findByRole("heading", { name: "Discover" });
    const nav = screen.getByRole("navigation", { name: "Main" });
    expect(
      await within(nav).findByRole("link", { name: "My Library, 1 waiting on you" }),
    ).toBeInTheDocument();
  });
});

describe("pages nested under My Reviews (IR-1085, D5)", () => {
  const myReviewsItem = () => screen.getByRole("link", { name: "My Reviews" }).closest("li")!;
  const linksUnder = () => within(myReviewsItem()).getAllByRole("link").map((l) => l.textContent?.trim());

  it("gives a coordinator the console under My Reviews, at its existing address, and no analytics", async () => {
    signIn(ROLES.ITSO, true, true);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(linksUnder()).toEqual(["My Reviews", "Office Console"]);
    const item = within(myReviewsItem());
    expect(item.getByRole("link", { name: "Office Console" })).toHaveAttribute("href", "/review/office");
    // Nested, not a second heading level: one list inside My Reviews' own row.
    expect(item.getByRole("list")).toBeInTheDocument();
    // Workflow analytics is RDCO's alone since IR-1216.
    expect(screen.queryByRole("link", { name: "Workflow Analytics" })).not.toBeInTheDocument();
  });

  it("gives an office member who is not a coordinator nothing nested, and no analytics (IR-1216)", async () => {
    signIn(ROLES.KTTO, true);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(linksUnder()).toEqual(["My Reviews"]);
    expect(screen.queryByRole("link", { name: "Office Console" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Workflow Analytics" })).not.toBeInTheDocument();
  });

  it("lists Workflow analytics in RDCO's group, not under My Reviews, and marks it there (IR-1216)", async () => {
    signIn(ROLES.RDCO, true, true);
    renderAt("/rdco/analytics");

    await screen.findByRole("heading", { name: "Workflow analytics" });
    expect(linksUnder()).not.toContain("Workflow Analytics");
    const nav = within(screen.getByRole("navigation", { name: "Main" }));
    const analytics = nav.getByRole("link", { name: "Workflow Analytics" });
    expect(analytics).toHaveAttribute("href", "/rdco/analytics");
    expect(analytics).toHaveAttribute("aria-current", "page");
    expect(nav.getByRole("link", { name: "My Reviews" })).not.toHaveAttribute("aria-current");
  });

  it.each([
    ["an Adviser with advisees", ROLES.ADVISER],
    ["a Student", ROLES.STUDENT],
    ["the System Admin", ROLES.SYSTEM_ADMIN],
  ])("shows %s neither page", async (_, role) => {
    signIn(role, true, true);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(screen.queryByRole("link", { name: "Office Console" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Workflow Analytics" })).not.toBeInTheDocument();
  });

  it("shows neither when the user has no review work, because they hang from My Reviews", async () => {
    signIn(ROLES.ITSO, false, true);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(screen.queryByRole("link", { name: "My Reviews" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Workflow Analytics" })).not.toBeInTheDocument();
  });

  it("marks the nested page you are on, and not My Reviews", async () => {
    signIn(ROLES.ITSO, true, true);
    renderAt("/review/office");

    await screen.findByRole("heading", { name: "Office console" });
    const nav = within(screen.getByRole("navigation", { name: "Main" }));
    expect(nav.getByRole("link", { name: "Office Console" })).toHaveAttribute("aria-current", "page");
    expect(nav.getByRole("link", { name: "My Reviews" })).not.toHaveAttribute("aria-current");
  });

  it("opens the office console from the sidebar", async () => {
    const user = userEvent.setup();
    signIn(ROLES.ITSO, true, true);
    renderAt("/review");

    await user.click(await screen.findByRole("link", { name: "Office Console" }));

    expect(await screen.findByRole("heading", { name: "Office console" })).toBeInTheDocument();
  });

  it("keeps the nested links named on the collapsed rail", async () => {
    useUIStore.setState({ sidebarCollapsed: true });
    signIn(ROLES.ITSO, true, true);
    const { container } = renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    for (const name of ["Office Console"]) {
      const link = screen.getByRole("link", { name });
      expect(within(link).getByText(name)).toHaveClass("md:sr-only");
    }
    await expectNoBlockingA11yViolations(container);
  });
});

// IR-1217: Help left the sidebar for Settings, which every role can open. The
// sign-in pages keep their own Help link, since a signed-out person has no Settings.
describe("Help is not in the sidebar (IR-1217)", () => {
  it.each(Object.values(ROLES))("is not there for %s, expanded or collapsed", async (role) => {
    signIn(role as RoleName, true);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const sidebar = within(screen.getByRole("complementary", { name: "Sidebar" }));
    expect(sidebar.queryByRole("link", { name: "Help" })).not.toBeInTheDocument();
  });

  it("is not on the collapsed rail either", async () => {
    useUIStore.setState({ sidebarCollapsed: true });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(within(screen.getByRole("complementary", { name: "Sidebar" })).queryByRole("link", { name: "Help" }))
      .not.toBeInTheDocument();
  });
});

describe("the account menu", () => {
  it.each([
    ["expanded", false],
    ["collapsed", true],
  ])("shows the saved profile photo in the %s sidebar and initials when there is no photo", async (_, collapsed) => {
    useUIStore.setState({ sidebarCollapsed: collapsed });
    signIn(ROLES.STUDENT);
    useAuthStore.setState((state) => ({
      user: state.user ? { ...state.user, photo_url: "/users/7/photo/?v=3" } : null,
    }));
    vi.spyOn(profileApi, "photo").mockResolvedValue({ data: new Blob(["photo"], { type: "image/png" }) } as never);
    vi.stubGlobal("URL", Object.assign(URL, {
      createObjectURL: vi.fn().mockReturnValue("blob:account-photo"),
      revokeObjectURL: vi.fn(),
    }));
    renderAt("/records/mine");

    const trigger = await screen.findByRole("button", { name: /account menu/ });
    await waitFor(() => expect(trigger.querySelector("img")).toHaveAttribute("src", "blob:account-photo"));
    expect(trigger.querySelector("img")).toHaveClass("h-8", "w-8");
    expect(profileApi.photo).toHaveBeenCalledWith("/users/7/photo/?v=3");
    fireEvent.error(trigger.querySelector("img")!);
    expect(within(trigger).getByText("AA")).toBeInTheDocument();
    expect(trigger.querySelector("img")).toBeNull();

    useAuthStore.setState((state) => ({
      user: state.user ? { ...state.user, photo_url: null } : null,
    }));
    expect(await within(trigger).findByText("AA")).toBeInTheDocument();
    expect(trigger.querySelector("img")).toBeNull();
  });

  it("falls back to the user's initials if the saved photo cannot be loaded", async () => {
    signIn(ROLES.STUDENT);
    useAuthStore.setState((state) => ({
      user: state.user ? { ...state.user, photo_url: "/users/7/photo/?v=3" } : null,
    }));
    vi.spyOn(profileApi, "photo").mockRejectedValue(new Error("Photo unavailable"));
    renderAt("/records/mine");

    const trigger = await screen.findByRole("button", { name: /account menu/ });
    expect(profileApi.photo).toHaveBeenCalledWith("/users/7/photo/?v=3");
    expect(await within(trigger).findByText("AA")).toBeInTheDocument();
    expect(trigger.querySelector("img")).toBeNull();
  });

  it("applies an appearance chosen with a press held like a person's, not only an instant click (IR-1419)", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("irisTheme", { preference: "light", setPreference: vi.fn() });
    useUIStore.setState({ themePreference: "light" });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await user.click(await screen.findByRole("button", { name: /account menu/ }));
    const tile = screen.getByRole("radio", { name: "Dark" }).closest("label")!;
    // Pressing a tile, which is not focusable, moves focus to the body. A
    // person's press lasts long enough for the menu's blur check to run
    // before the button comes back up.
    await user.pointer({ keys: "[MouseLeft>]", target: tile });
    await act(() => new Promise((resolve) => setTimeout(resolve, 20)));
    await user.pointer({ keys: "[/MouseLeft]", target: tile });

    expect(useUIStore.getState().themePreference).toBe("dark");
    expect(screen.getByRole("radio", { name: "Dark" })).toBeChecked();
  });

  it("still closes when focus tabs out of it or a click lands outside it (IR-1419)", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    const trigger = await screen.findByRole("button", { name: /account menu/ });
    await user.click(trigger);
    const signOut = screen.getByRole("button", { name: "Sign out" });
    signOut.focus();
    await user.tab();
    expect(screen.queryByRole("group", { name: "Appearance" })).toBeNull();

    await user.click(trigger);
    expect(screen.getByRole("group", { name: "Appearance" })).toBeInTheDocument();
    await user.click(document.body);
    expect(screen.queryByRole("group", { name: "Appearance" })).toBeNull();
  });

  it("shows the saved appearance and changes it by keyboard without leaving the page", async () => {
    const user = userEvent.setup();
    const setPreference = vi.fn();
    vi.stubGlobal("irisTheme", { preference: "system", setPreference });
    useUIStore.setState({ themePreference: "system" });
    // System stays selected even when the OS currently resolves the page dark.
    document.documentElement.dataset.theme = "dark";
    signIn(ROLES.STUDENT);
    const { container } = renderAt("/records/mine");

    const trigger = await screen.findByRole("button", { name: /account menu/ });
    await user.click(trigger);
    const appearanceGroup = screen.getByRole("group", { name: "Appearance" });
    const group = within(appearanceGroup);
    const radios = group.getAllByRole("radio");
    expect(radios.map((radio) => (radio as HTMLInputElement).value)).toEqual(["light", "dark", "system"]);
    expect(appearanceGroup.querySelector("div")).toHaveClass("grid", "grid-cols-3", "min-w-0");
    const system = group.getByRole("radio", { name: "System" });
    expect(system).toBeChecked();
    const dark = group.getByRole("radio", { name: "Dark" });
    expect(dark).not.toBeChecked();
    const tiles = radios.map((radio) => radio.closest("label")!);
    expect(tiles).toHaveLength(3);
    for (const tile of tiles) {
      expect(tile).toHaveClass("min-w-0");
      expect(tile.querySelector("[data-appearance-tile]")).toHaveClass("min-h-11", "min-w-0");
    }
    expect(tiles.map((tile) => tile.querySelector("[data-appearance-preview]")?.getAttribute("aria-hidden")))
      .toEqual(["true", "true", "true"]);
    expect(tiles.map((tile) => tile.querySelector("[data-appearance-preview] [data-preview-palette]")?.getAttribute("data-preview-palette")))
      .toEqual(["light", "dark", "light"]);
    const systemPreview = tiles[2].querySelector("[data-appearance-preview]");
    expect(systemPreview?.querySelectorAll("[data-preview-palette]")).toHaveLength(2);
    expect(systemPreview?.querySelector('[data-preview-palette="dark"]')).toBeInTheDocument();
    expect(tiles[0].querySelector("[data-appearance-preview]")?.nextElementSibling?.textContent).toBe("Light");
    expect(tiles[0].querySelector('[data-preview-palette="light"]')).toHaveClass("bg-white");
    expect(tiles[1].querySelector('[data-preview-palette="dark"]')).toHaveClass("bg-stone-950");
    expect(tiles[2].querySelector("[data-appearance-tile]")).toHaveClass(
      "peer-checked:bg-selected/60",
      "peer-focus-visible:ring-2",
    );
    await expectNoBlockingA11yViolations(container);
    const darkOption = dark.closest("label");
    expect(darkOption).not.toBeNull();
    expect(darkOption?.querySelector("[data-appearance-tile]")).toHaveClass("min-h-11");
    // Native radio arrow-key navigation updates the preference without dismissing the menu.
    system.focus();
    await user.keyboard("{ArrowRight}");
    expect(group.getByRole("radio", { name: "Light" })).toBeChecked();
    expect(setPreference).toHaveBeenNthCalledWith(1, "light");
    // Click the full option surface, away from its visually-hidden radio.
    await user.click(darkOption!);
    expect(dark).toBeChecked();
    expect(setPreference).toHaveBeenNthCalledWith(2, "dark");
    expect(setPreference).toHaveBeenCalledTimes(2);
    await user.click(group.getByText("Light"));
    expect(group.getByRole("radio", { name: "Light" })).toBeChecked();
    expect(setPreference).toHaveBeenNthCalledWith(3, "light");
    expect(setPreference).toHaveBeenCalledTimes(3);
    await user.keyboard("{Escape}");
    expect(trigger).toHaveFocus();
    expect(screen.getByRole("heading", { name: "My Library" })).toBeVisible();
  });

  // IR-933: Profile (who you are) and Settings (your account) are two pages.
  // IR-1085: Help moved to the sidebar footer, so it is not listed here.
  it("holds Profile, Settings and Sign out, and no longer Help", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    const trigger = await screen.findByRole("button", { name: /Ana Adviser.*account menu/ });
    expect(trigger).toHaveAttribute("aria-expanded", "false");
    await user.click(trigger);

    expect(trigger).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("link", { name: "Profile" })).toHaveAttribute("href", "/profile");
    expect(screen.getByRole("link", { name: "Settings" })).toHaveAttribute("href", "/settings");
    expect(screen.queryByRole("link", { name: "Settings & Profile" })).not.toBeInTheDocument();
    // Help is in Settings since IR-1217: not in this menu, nor anywhere in the sidebar.
    const menu = document.getElementById(trigger.getAttribute("aria-controls")!)!;
    // Notifications left this menu for the sidebar's list (IR-1288; it was
    // added here by IR-1137), so it is not reachable twice.
    expect(within(menu).getAllByRole("link").map((l) => l.textContent)).toEqual(["Profile", "Settings"]);
    expect(within(menu).queryByRole("link", { name: "Help" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Help" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeInTheDocument();
  });

  // IR-1307: a long address stays on one line, cut short, with the whole of it on hover.
  it("keeps the email on one line, cut short, with the full address as its title", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await user.click(await screen.findByRole("button", { name: /account menu/ }));
    const email = screen.getByText("adviser@cit.edu");
    expect(email).toHaveAttribute("title", "adviser@cit.edu");
    expect(email).toHaveClass("truncate");
  });

  it("opens Profile and Settings, each closing the menu behind it", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await user.click(await screen.findByRole("button", { name: /account menu/ }));
    await user.click(screen.getByRole("link", { name: "Profile" }));
    expect(await screen.findByRole("heading", { name: "Profile" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Sign out" })).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /account menu/ }));
    await user.click(screen.getByRole("link", { name: "Settings" }));
    expect(await screen.findByRole("heading", { name: "Settings" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Sign out" })).not.toBeInTheDocument();
  });

  it("closes on Escape and gives focus back to its button", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    const trigger = await screen.findByRole("button", { name: /account menu/ });
    await user.click(trigger);
    await user.keyboard("{Escape}");

    expect(screen.queryByRole("button", { name: "Sign out" })).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });

  // IR-778, WCAG 2.5.3 Label in Name: a speech-input user says what the button
  // shows, so its name must begin with the visible name and role, in order.
  // The name is computed from that visible text, never set beside it in an
  // `aria-label`: axe's `label-content-name-mismatch` flagged the old label in
  // Chromium, but cannot see the mismatch under jsdom, which has no layout.
  it.each([
    ["expanded", false],
    ["collapsed", true],
  ])("is named by the name and role it shows (%s rail)", async (_, collapsed) => {
    useUIStore.setState({ sidebarCollapsed: collapsed });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    const trigger = await screen.findByRole("button", { name: /account menu/ });
    expect(trigger).toHaveAccessibleName("Ana Adviser, Student, account menu");
    expect(trigger).not.toHaveAttribute("aria-label");
  });

  it("signs out", async () => {
    const user = userEvent.setup();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await user.click(await screen.findByRole("button", { name: /account menu/ }));
    await user.click(screen.getByRole("button", { name: "Sign out" }));

    expect(authApi.logout).toHaveBeenCalled();
    expect(useAuthStore.getState().user).toBeNull();
  });
});

describe("the phone drawer", () => {
  it("is out of the tab order while it is closed", async () => {
    atPhoneWidth();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(screen.getByRole("complementary", { name: "Sidebar", hidden: true })).toHaveAttribute("inert");
  });

  it("takes focus when opened, leaves the page behind inert, and closes on Escape", async () => {
    const user = userEvent.setup();
    atPhoneWidth();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    const page = await screen.findByRole("heading", { name: "My Library" });
    const openMenu = screen.getByRole("button", { name: "Open menu" });
    await user.click(openMenu);

    const sidebar = screen.getByRole("complementary", { name: "Sidebar" });
    expect(sidebar).not.toHaveAttribute("inert");
    expect(within(sidebar).getByRole("button", { name: "Close menu" })).toHaveFocus();
    expect(page.closest("[inert]")).not.toBeNull();

    await user.keyboard("{Escape}");
    expect(useUIStore.getState().sidebarOpen).toBe(false);
    expect(openMenu).toHaveFocus();
  });
});

// Every control a phone reader touches is at least 44px (IR-1092, audit RES-02).
// jsdom has no layout, so what is checked is the size the markup asks for below
// `md`, where the shell is a drawer; from `md` the pointer sizes come back. The
// measured look at 390 and 360 px is the by-hand check on the PR.
describe("touch targets in the phone drawer (IR-1092)", () => {
  async function openDrawer() {
    const user = userEvent.setup();
    atPhoneWidth();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");
    await user.click(await screen.findByRole("button", { name: "Open menu" }));
    return { user, sidebar: screen.getByRole("complementary", { name: "Sidebar" }) };
  }

  it("makes Close menu and Open menu 44px squares", async () => {
    const { sidebar } = await openDrawer();

    expect(within(sidebar).getByRole("button", { name: "Close menu" })).toHaveClass("h-11", "w-11", "md:hidden");
    expect(screen.getByRole("button", { name: "Open menu", hidden: true })).toHaveClass("w-11", "h-11");
  });

  it("makes every navigation link at least 44px tall, and compact again from md", async () => {
    const { sidebar } = await openDrawer();

    // Help left the sidebar for Settings (IR-1217); the nav links remain.
    const links = within(within(sidebar).getByRole("navigation", { name: "Main" })).getAllByRole("link");
    expect(links.length).toBeGreaterThan(2);
    for (const link of links) expect(link).toHaveClass("min-h-11", "md:min-h-0", "touch:min-h-11");
  });

  it("makes the account menu's Profile, Settings and Sign out at least 44px tall", async () => {
    const { user, sidebar } = await openDrawer();

    const trigger = within(sidebar).getByRole("button", { name: /account menu/ });
    await user.click(trigger);
    // The account menu's own links, not the nav's.
    const menu = within(document.getElementById(trigger.getAttribute("aria-controls")!)!);

    for (const item of [
      menu.getByRole("link", { name: "Profile" }),
      menu.getByRole("link", { name: "Settings" }),
      screen.getByRole("button", { name: "Sign out" }),
    ]) {
      expect(item).toHaveClass("min-h-11", "md:min-h-0", "touch:min-h-11");
    }
  });
});

describe("the phone drawer and its account menu", () => {
  it("closes only the account menu on Escape, not the drawer around it", async () => {
    const user = userEvent.setup();
    atPhoneWidth();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await user.click(await screen.findByRole("button", { name: "Open menu" }));
    const trigger = screen.getByRole("button", { name: /account menu/ });
    await user.click(trigger);
    await user.keyboard("{Escape}");

    expect(screen.queryByRole("button", { name: "Sign out" })).not.toBeInTheDocument();
    expect(useUIStore.getState().sidebarOpen).toBe(true);
    expect(trigger).toHaveFocus();
  });

  it("closes after a link is chosen without pulling focus back to Open menu", async () => {
    const user = userEvent.setup();
    atPhoneWidth();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    const openMenu = await screen.findByRole("button", { name: "Open menu" });
    await user.click(openMenu);
    await user.click(within(screen.getByRole("navigation", { name: "Main" })).getByRole("link", { name: "Discover" }));

    expect(await screen.findByRole("heading", { name: "Discover" })).toBeInTheDocument();
    expect(useUIStore.getState().sidebarOpen).toBe(false);
    expect(openMenu).not.toHaveFocus();
  });

  // IR-1260: the phone keeps Open menu and Close menu; it has no sidebar
  // button and no [ key (a phone has no keyboard to press it on).
  it("has no sidebar button and ignores [", async () => {
    const user = userEvent.setup();
    atPhoneWidth();
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    await user.keyboard("[[");
    expect(useUIStore.getState().sidebarOpen).toBe(false);
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);
    // jsdom applies no CSS: the button is in the tree but its wrapper is
    // `hidden md:flex`, which is what keeps it off a phone.
    expect(screen.getByRole("button", { name: "Collapse sidebar" }).closest(".md\\:flex")).toHaveClass("hidden");
  });
});

describe.each([768, 1023])("the tablet icon rail at %i px (IR-1086)", (width) => {
  const LABELS = /^(Discover|Ask IRIS|My Library|Calls & Conferences)$/;

  it("shows the rail whatever width the reader saved, with every control found by role and name", async () => {
    atWidth(width);
    useUIStore.setState({ sidebarCollapsed: false });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const sidebar = screen.getByRole("complementary", { name: "Sidebar" });
    const nav = within(sidebar).getByRole("navigation", { name: "Main" });
    for (const name of ["Discover", "Ask IRIS", "My Library", "Calls & Conferences"]) {
      expect(within(nav).getByRole("link", { name })).toBeInTheDocument();
    }
    // The labels stay in the tree as screen-reader text, not display:none.
    for (const label of within(nav).getAllByText(LABELS)) {
      expect(label).toHaveClass("md:sr-only");
    }
    expect(within(sidebar).getByRole("button", { name: "Expand sidebar" })).toBeInTheDocument();
    // Notifications is a link in the list above, not a bell in the header.
    expect(within(nav).getByRole("link", { name: /^Notifications/ })).toBeInTheDocument();
    expect(within(sidebar).queryByRole("button", { name: /^Notifications/ })).not.toBeInTheDocument();
    expect(within(sidebar).getByRole("button", { name: /account menu/ })).toBeInTheDocument();
    expect(sidebar).toHaveClass("md:w-rail");
    expect(sidebar).not.toHaveAttribute("inert");
  });

  it("leaves the page the rail's margin until the window reaches 1024 px", async () => {
    atWidth(width);
    useUIStore.setState({ sidebarCollapsed: false });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const content = screen.getByRole("main").parentElement!;
    expect(content).toHaveClass("md:ml-rail");
    // The full sidebar's margin starts at lg (1024 px), not at md.
    expect(content).toHaveClass("lg:ml-64");
    expect(content).not.toHaveClass("md:ml-64");
  });

  it("shows a tooltip naming each link on hover and on keyboard focus", async () => {
    const user = userEvent.setup();
    atWidth(width);
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    const navElement = await screen.findByRole("navigation", { name: "Main" });
    const nav = within(navElement);
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();

    await user.hover(nav.getByRole("link", { name: "Ask IRIS" }));
    expect(await screen.findByRole("tooltip")).toHaveTextContent("Ask IRIS");
    await user.unhover(nav.getByRole("link", { name: "Ask IRIS" }));
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();

    // Tab past the mark to the first link.
    while (!navElement.contains(document.activeElement)) await user.tab();
    const focused = document.activeElement as HTMLElement;
    expect(focused).toHaveAccessibleName("Discover");
    expect(await screen.findByRole("tooltip")).toHaveTextContent("Discover");
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
  });

  it("gives the IRIS mark (the expand button) and the account button a tooltip too", async () => {
    const user = userEvent.setup();
    atWidth(width);
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    const sidebar = within(await screen.findByRole("complementary", { name: "Sidebar" }));
    await user.hover(sidebar.getByRole("button", { name: "Expand sidebar" }));
    expect(await screen.findByRole("tooltip")).toHaveTextContent("Expand sidebar");
    await user.hover(sidebar.getByRole("button", { name: /account menu/ }));
    expect(await screen.findByRole("tooltip")).toHaveTextContent("Ana Adviser");
  });

  it("opens and closes the full sidebar over the page on [, returning focus to the sidebar button", async () => {
    const user = userEvent.setup();
    atWidth(width);
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    await user.keyboard("[[");
    expect(useUIStore.getState().sidebarOpen).toBe(true);
    expect(screen.getByRole("button", { name: "Collapse sidebar" })).toHaveFocus();

    await user.keyboard("[[");
    expect(useUIStore.getState().sidebarOpen).toBe(false);
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toHaveFocus();
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);
  });

  it("opens the full sidebar over the page from the sidebar button, without saving a preference", async () => {
    const user = userEvent.setup();
    atWidth(width);
    useUIStore.setState({ sidebarCollapsed: false });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    const page = await screen.findByRole("heading", { name: "My Library" });
    await user.click(screen.getByRole("button", { name: "Expand sidebar" }));

    const sidebar = screen.getByRole("complementary", { name: "Sidebar" });
    expect(sidebar).toHaveClass("md:w-64");
    const nav = within(sidebar).getByRole("navigation", { name: "Main" });
    for (const label of within(nav).getAllByText(LABELS)) {
      expect(label).not.toHaveClass("md:sr-only");
    }
    expect(within(sidebar).getByRole("button", { name: "Collapse sidebar" })).toHaveFocus();
    expect(page.closest("[inert]")).not.toBeNull();
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);

    await user.keyboard("{Escape}");
    expect(useUIStore.getState().sidebarOpen).toBe(false);
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toHaveFocus();
  });

  it("closes the full sidebar when a link is chosen", async () => {
    const user = userEvent.setup();
    atWidth(width);
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await user.click(await screen.findByRole("button", { name: "Expand sidebar" }));
    await user.click(within(screen.getByRole("navigation", { name: "Main" })).getByRole("link", { name: "Discover" }));

    expect(await screen.findByRole("heading", { name: "Discover" })).toBeInTheDocument();
    expect(useUIStore.getState().sidebarOpen).toBe(false);
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toBeInTheDocument();
  });

  it("closes the opened sidebar when the window widens to the desktop, and keeps the rail when it narrows", async () => {
    const user = userEvent.setup();
    const resizeTo = atWidth(width);
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await user.click(await screen.findByRole("button", { name: "Expand sidebar" }));
    expect(useUIStore.getState().sidebarOpen).toBe(true);

    resizeTo(1280);
    expect(useUIStore.getState().sidebarOpen).toBe(false);
    expect(screen.getByRole("button", { name: "Collapse sidebar" })).toBeInTheDocument();

    resizeTo(width);
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toBeInTheDocument();
    expect(useUIStore.getState().sidebarCollapsed).toBe(false);
  });

  it("has no serious or critical accessibility violations", async () => {
    atWidth(width);
    signIn(ROLES.RDCO, true);
    const { container } = renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    await expectNoBlockingA11yViolations(container);
  });
});

describe("the full sidebar from 1024 px (IR-1086)", () => {
  it("shows labels and keeps the reader's saved collapse, with the margin to match", async () => {
    atWidth(1024);
    useUIStore.setState({ sidebarCollapsed: false });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    const sidebar = screen.getByRole("complementary", { name: "Sidebar" });
    expect(sidebar).toHaveClass("md:w-64");
    expect(screen.getByRole("button", { name: "Collapse sidebar" })).toBeInTheDocument();
    expect(screen.getByRole("main").parentElement).toHaveClass("lg:ml-64");
  });

  it("still collapses to the rail when the reader chose that", async () => {
    atWidth(1280);
    useUIStore.setState({ sidebarCollapsed: true });
    signIn(ROLES.STUDENT);
    renderAt("/records/mine");

    await screen.findByRole("heading", { name: "My Library" });
    expect(screen.getByRole("complementary", { name: "Sidebar" })).toHaveClass("md:w-rail");
    expect(screen.getByRole("main").parentElement).not.toHaveClass("lg:ml-64");
  });
});

describe("the My Reviews route", () => {
  it("sends a user with no review work to Discover", async () => {
    signIn(ROLES.ADVISER, false);
    renderAt("/review");

    expect(await screen.findByRole("heading", { name: "Discover" })).toBeInTheDocument();
  });

  it("opens for a user with review work", async () => {
    signIn(ROLES.KTTO, true);
    renderAt("/review");

    expect(await screen.findByRole("heading", { name: "My Reviews" })).toBeInTheDocument();
  });
});
