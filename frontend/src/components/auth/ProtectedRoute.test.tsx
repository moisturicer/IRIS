/**
 * The route guard's four states, asserted through what a visitor sees (IR-236). Redirecting before
 * hydration finishes signs everyone out on a cold boot, so all four are pinned.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Route, Routes, useLocation } from "react-router-dom";

import { authApi } from "@/api/auth";
import { useAuthStore } from "@/store/auth.store";
import { ROLES } from "@/lib/constants";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { expiredToken, makeUser, validToken } from "@/test/authFixtures";
import { act, renderScreen, screen } from "@/test/render";

import { ProtectedRoute } from "./ProtectedRoute";

/**
 * Stands in for the login screen so the test can see what the guard sent it. Real headings, because
 * `aria-label` on a role-less element is not reliably announced.
 */
function LoginStub() {
  const location = useLocation();
  const state = (location.state ?? {}) as { from?: string; reason?: string; code?: string };
  return (
    <div>
      <h1>Sign in</h1>
      <h2>{`destination ${state.from ?? "none"}`}</h2>
      <h2>{`reason ${state.reason ?? "none"}`}</h2>
      <h2>{`code ${state.code ?? "none"}`}</h2>
    </div>
  );
}

function renderGuardAt(route: string) {
  return renderScreen(
    <Routes>
      <Route path="/login" element={<LoginStub />} />
      <Route element={<ProtectedRoute allowedRoles={[ROLES.KTTO]} />}>
        <Route path="/review/:id/evaluate" element={<h1>Evaluate</h1>} />
        <Route path="/review" element={<h1>Review queue</h1>} />
      </Route>
    </Routes>,
    { route },
  );
}

/** The store is a module-level singleton, so each test starts from a clean one. */
beforeEach(() => {
  useAuthStore.setState({
    user: null,
    accessToken: null,
    isAuthenticated: false,
    authReady: false,
    sessionLost: null,
    signedOut: false,
  });
  sessionStorage.clear();
});

describe("the route guard", () => {
  it("waits while hydration is still running, and does not redirect", () => {
    // The cold-boot case: the refresh token is read asynchronously, so early in a page load there is no
    // access token and no evidence of no session. Treating that as signed out bounced valid sessions.
    useAuthStore.setState({ authReady: false, accessToken: null });

    renderGuardAt("/review/12/evaluate");

    expect(screen.queryByRole("heading", { name: "Sign in" })).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Evaluate" })).not.toBeInTheDocument();

    // Asserted on contents, not name: ARIA does not compute a `status` region's name from content, and a
    // live region announces the text inside it.
    const waiting = screen.getByRole("status");
    expect(waiting).toHaveTextContent("Loading…");
    expect(waiting).toHaveAttribute("aria-live", "polite");
  });

  it("sends a visitor with no session to sign in, carrying the page they asked for", () => {
    useAuthStore.setState({ authReady: true, accessToken: null });

    renderGuardAt("/review/12/evaluate");

    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "destination /review/12/evaluate" })).toBeInTheDocument();
  });

  it("carries the query string and fragment of the page they asked for", () => {
    useAuthStore.setState({ authReady: true, accessToken: null });

    renderGuardAt("/review?status=pending#row-3");

    expect(screen.getByRole("heading", { name: "destination /review?status=pending#row-3" })).toBeInTheDocument();
  });

  it("keeps its own reason when the session expired, and still carries the destination", () => {
    // An expired session and an absent one are different events to the person
    // in front of the screen: one of them deserves "you were signed out", the
    // other deserves silence. The destination rides along with both.
    useAuthStore.setState({
      authReady: true,
      accessToken: expiredToken(),
      user: makeUser(),
      isAuthenticated: true,
    });

    renderGuardAt("/review/12/evaluate");

    expect(screen.getByRole("heading", { name: "reason session_expired" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "destination /review/12/evaluate" })).toBeInTheDocument();
  });

  // IR-1081: a failed session restore leaves no token, which used to look like "never signed in".
  it("explains a session that could not be restored on load, and keeps the destination", () => {
    useAuthStore.setState({ authReady: true, accessToken: null, sessionLost: { code: null } });

    renderGuardAt("/review/12/evaluate");

    expect(screen.getByRole("heading", { name: "reason session_expired" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "code session_lost" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "destination /review/12/evaluate" })).toBeInTheDocument();
  });

  it("passes on the reason the server gave for a lost session", () => {
    useAuthStore.setState({
      authReady: true,
      accessToken: null,
      sessionLost: { code: "session_ended_revoked" },
    });

    renderGuardAt("/review/12/evaluate");

    expect(screen.getByRole("heading", { name: "code session_ended_revoked" })).toBeInTheDocument();
  });

  it("falls back to the generic message for a reason the login screen does not know", () => {
    useAuthStore.setState({
      authReady: true,
      accessToken: null,
      sessionLost: { code: "token_not_valid" },
    });

    renderGuardAt("/review/12/evaluate");

    expect(screen.getByRole("heading", { name: "code session_lost" })).toBeInTheDocument();
  });

  it("says nothing about a reason when there was simply no session", () => {
    useAuthStore.setState({ authReady: true, accessToken: null });

    renderGuardAt("/review/12/evaluate");

    expect(screen.getByRole("heading", { name: "reason none" })).toBeInTheDocument();
  });

  it("carries no destination and no reason after a deliberate sign-out (IR-1242)", async () => {
    // Signing out is not a visitor asking for this page: the next person to
    // sign in on this device must not be sent back to it.
    vi.spyOn(authApi, "logout").mockResolvedValue({} as never);
    useAuthStore.getState().login(makeUser(), validToken());
    useAuthStore.setState({ authReady: true });
    renderGuardAt("/review/12/evaluate");
    expect(screen.getByRole("heading", { name: "Evaluate" })).toBeInTheDocument();

    await act(() => useAuthStore.getState().signOut());

    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "destination none" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "reason none" })).toBeInTheDocument();
  });

  it("carries the destination again once someone signs in after a sign-out (IR-1242)", () => {
    useAuthStore.setState({ signedOut: true });
    useAuthStore.getState().login(makeUser(), validToken());
    useAuthStore.setState({ authReady: true, accessToken: null });

    renderGuardAt("/review/12/evaluate");

    expect(screen.getByRole("heading", { name: "destination /review/12/evaluate" })).toBeInTheDocument();
  });

  it("renders the route for a valid token with a permitted role", () => {
    useAuthStore.setState({
      authReady: true,
      accessToken: validToken(),
      user: makeUser(),
      isAuthenticated: true,
    });

    renderGuardAt("/review/12/evaluate");

    expect(screen.getByRole("heading", { name: "Evaluate" })).toBeInTheDocument();
  });

  it("refuses a signed-in user who lacks the role, rather than bouncing them to sign in", () => {
    // Refused is not signed out: the login screen would invite them to sign in again for nothing.
    useAuthStore.setState({
      authReady: true,
      accessToken: validToken({ user_id: 9, role_id: 1 }),
      user: makeUser({ id: 9, role: 1, role_name: ROLES.STUDENT }),
      isAuthenticated: true,
    });

    renderGuardAt("/review/12/evaluate");

    expect(screen.queryByRole("heading", { name: "Sign in" })).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /access denied/i })).toBeInTheDocument();
  });

  it("shows a signed-in user with no role where their account stands, not a refusal", () => {
    // Regression (IR-537): role gates refused a role-less applicant before the pending screen could show.
    useAuthStore.setState({
      authReady: true,
      accessToken: validToken({ user_id: 11, role_id: null }),
      user: makeUser({
        id: 11,
        role: null,
        role_name: null,
        role_request: { status: "pending", requested_role: "Student" },
      }),
      isAuthenticated: true,
    });

    renderGuardAt("/review/12/evaluate");

    expect(screen.queryByRole("heading", { name: /access denied/i })).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: "Waiting for approval" })).toBeInTheDocument();
  });

  it("has no serious or critical accessibility violations while waiting", async () => {
    useAuthStore.setState({ authReady: false, accessToken: null });

    const { container } = renderGuardAt("/review/12/evaluate");

    await expectNoBlockingA11yViolations(container);
  });

  it("has no serious or critical accessibility violations when it refuses", async () => {
    // The redirect states are not scanned: they render the login screen, which has its own suite.
    useAuthStore.setState({
      authReady: true,
      accessToken: validToken({ user_id: 9, role_id: 1 }),
      user: makeUser({ id: 9, role: 1, role_name: ROLES.STUDENT }),
      isAuthenticated: true,
    });

    const { container } = renderGuardAt("/review/12/evaluate");

    await expectNoBlockingA11yViolations(container);
  });
});
