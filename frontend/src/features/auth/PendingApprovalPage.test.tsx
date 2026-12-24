/** The pending-approval screen tells waiting from declined (IR-537), read from the user's `role_request`. */
import { afterEach, describe, expect, it, vi } from "vitest";

import { authApi } from "@/api/auth";
import { useAuthStore } from "@/store/auth.store";
import type { OwnRoleRequest } from "@/types/auth";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { makeUser } from "@/test/authFixtures";
import { renderScreen, screen, userEvent, waitFor } from "@/test/render";

import { PendingApprovalPage } from "./PendingApprovalPage";

function signInAs(roleRequest: OwnRoleRequest | null) {
  useAuthStore.setState({
    user: makeUser({
      email: "applicant@cit.edu",
      first_name: "Ana",
      last_name: "Reyes",
      role: null,
      role_name: null,
      role_request: roleRequest,
    }),
    accessToken: "access",
    isAuthenticated: true,
  });
  return renderScreen(<PendingApprovalPage />);
}

const PENDING: OwnRoleRequest = { status: "pending", requested_role: "Adviser" };
const DECLINED: OwnRoleRequest = { status: "declined", requested_role: "Student" };

/** Any promise of turnaround: the server backs none. */
const TURNAROUND = /\b(?:business days?|days?|hours?|weeks?|shortly|soon|typically)\b/i;

afterEach(() => {
  vi.restoreAllMocks();
  useAuthStore.setState({ user: null, accessToken: null, isAuthenticated: false });
});

describe("a pending request", () => {
  it("says an administrator is reviewing it, for which role, and where the decision will be emailed", () => {
    signInAs(PENDING);

    expect(screen.getByRole("heading", { level: 2, name: "Waiting for approval" })).toBeInTheDocument();
    expect(
      screen.getByText(
        "An administrator is reviewing your request to join as an Adviser. You'll get an email at applicant@cit.edu when they decide.",
      ),
    ).toBeInTheDocument();
  });

  it("shows who the person registered as", () => {
    signInAs(PENDING);

    const registered = screen.getByRole("group", { name: "Registered as" });
    expect(registered).toHaveTextContent("Ana Reyes");
    expect(registered).toHaveTextContent("applicant@cit.edu");
    expect(registered).toHaveTextContent("Adviser");
  });

  it("promises no turnaround time", () => {
    const { container } = signInAs(PENDING);
    expect(container.textContent).not.toMatch(TURNAROUND);
  });

  it("has no serious or critical accessibility violations", async () => {
    const { container } = signInAs(PENDING);
    await expectNoBlockingA11yViolations(container);
  });
});

describe("a declined request", () => {
  it("says it was not approved, and who to contact", () => {
    signInAs(DECLINED);

    expect(screen.getByRole("heading", { level: 2, name: "Request not approved" })).toBeInTheDocument();
    expect(
      screen.getByText(
        "Your request to join as a Student was not approved. Contact an administrator if you think this is a mistake.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(/reviewing/i)).not.toBeInTheDocument();
  });

  it("promises nowhere that the account will open", () => {
    const { container } = signInAs(DECLINED);
    expect(container.textContent).not.toMatch(/opens once RDCO approves/);
  });

  it("still shows who the person registered as", () => {
    signInAs(DECLINED);

    const registered = screen.getByRole("group", { name: "Registered as" });
    expect(registered).toHaveTextContent("Ana Reyes");
    expect(registered).toHaveTextContent("Student");
  });

  it("promises no turnaround time", () => {
    const { container } = signInAs(DECLINED);
    expect(container.textContent).not.toMatch(TURNAROUND);
  });

  it("has no serious or critical accessibility violations", async () => {
    const { container } = signInAs(DECLINED);
    await expectNoBlockingA11yViolations(container);
  });
});

describe("no request at all", () => {
  // Neither "reviewing" nor "declined" is true of a user with no role and no request.
  it("claims neither a review nor a decline", () => {
    signInAs(null);

    expect(screen.getByRole("heading", { level: 2, name: "No role assigned" })).toBeInTheDocument();
    expect(screen.queryByText(/reviewing|not approved/i)).not.toBeInTheDocument();
    expect(screen.getByText(/Contact an administrator/)).toBeInTheDocument();
  });
});

describe("signing out", () => {
  it("revokes the refresh token and logs the user out", async () => {
    const logout = vi.spyOn(authApi, "logout").mockResolvedValue({ data: {} } as never);
    const user = userEvent.setup();
    signInAs(PENDING);

    await user.click(screen.getByRole("button", { name: "Sign out" }));

    expect(logout).toHaveBeenCalledWith(); // ADR-072: the token is in its HttpOnly cookie
    await waitFor(() => expect(useAuthStore.getState().isAuthenticated).toBe(false));
    expect(useAuthStore.getState().user).toBeNull();
  });

  it("logs the user out even when the revoke request fails", async () => {
    vi.spyOn(authApi, "logout").mockRejectedValue(new Error("offline"));
    const user = userEvent.setup();
    signInAs(DECLINED);

    await user.click(screen.getByRole("button", { name: "Sign out" }));

    await waitFor(() => expect(useAuthStore.getState().isAuthenticated).toBe(false));
  });
});

/** The reader is signed in, so the masthead offers no sign-in or register link. */
describe.each([
  { standing: "pending", request: PENDING, title: "Waiting for approval" },
  { standing: "declined", request: DECLINED, title: "Request not approved" },
  { standing: "no-request", request: null, title: "No role assigned" },
])("the frame for a $standing account", ({ request, title }) => {
  it("names IRIS and the pilot institution in the masthead, the page's only top-level heading", () => {
    signInAs(request);

    const [masthead, ...others] = screen.getAllByRole("heading", { level: 1 });
    expect(others).toEqual([]);
    expect(masthead).toHaveAccessibleName(/IRIS/);
    expect(masthead).toHaveAccessibleName(/Cebu Institute of Technology/);
    expect(screen.getByRole("heading", { level: 2, name: title })).toBeInTheDocument();
  });

  it("labels the sheet with an Account status tab, and draws no brand panel", () => {
    signInAs(request);

    expect(screen.getByText("Account status")).toBeInTheDocument();
    expect(screen.queryByRole("complementary")).not.toBeInTheDocument();
  });

  it("shows no headline, and no link to sign in or register", () => {
    signInAs(request);

    expect(screen.queryByText(/Your research has/)).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /sign in|create an account/i })).not.toBeInTheDocument();
  });

  it("offers privacy and terms in the shared entry footer", () => {
    signInAs(request);

    expect(screen.getByRole("contentinfo")).not.toHaveTextContent("Pilot institution:");
    expect(screen.getByRole("link", { name: "Data privacy" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Terms" })).toBeInTheDocument();
  });
});

describe("role_request", () => {
  // An applicant's own state: nothing else should start branching on it (IR-537).
  const SOURCES = import.meta.glob<string>("/src/**/*.{ts,tsx}", {
    query: "?raw",
    import: "default",
    eager: true,
  });

  it("is read only by the pending screen and declared only in the auth types", () => {
    const readers = Object.entries(SOURCES)
      .filter(([path]) => !/\.test\.tsx?$/.test(path) && !path.startsWith("/src/test/"))
      .filter(([, text]) => text.includes("role_request"))
      .map(([path]) => path)
      .sort();

    expect(readers).toEqual(["/src/features/auth/PendingApprovalPage.tsx", "/src/types/auth.ts"]);
  });
});
