/**
 * The login screen, asserted through the accessible tree (IR-210).
 *
 * This file is the tracer bullet for the frontend test seam. IR-204 repaired
 * this screen's accessibility by hand and recorded the result in a PR body;
 * that evidence was true when written and stopped being checkable the moment
 * the file was next edited. These tests convert it into a standing assertion.
 *
 * **Every query goes through the accessible tree** -- by role and accessible
 * name, or by label. None by class name, `data-testid`, or component internals.
 * That is not a style rule: the accessible tree is what a screen reader walks,
 * so a test that can still find a control after its label association breaks is
 * a test that cannot detect the bug this suite exists to catch.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { Route, Routes, useLocation } from "react-router-dom";

import { authApi } from "@/api/auth";
import { noticeApi } from "@/api/notice";
import { useAuthStore } from "@/store/auth.store";
import { useUIStore } from "@/store/ui.store";
import { landingPathFor } from "@/lib/landing";
import { rememberSessionAccount } from "@/lib/authSession";
import { ROLES } from "@/lib/constants";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { expiredToken, makeUser, validToken } from "@/test/authFixtures";
import { act, renderScreen, screen, userEvent, waitFor, within } from "@/test/render";

import LoginPage from "./LoginPage";

describe("the login screen", () => {
  it("gives every control an accessible name", () => {
    renderScreen(<LoginPage />, { route: "/login" });

    // `getByRole` resolves the name the way an assistive technology would --
    // through the <label for>, not the visible text's position on screen.
    expect(screen.getByRole("textbox", { name: "Email address" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();

    // A password input has no implicit ARIA role, so it is unreachable by role
    // and is queried by its label instead. Still the accessible tree.
    expect(screen.getByLabelText("Password")).toBeInTheDocument();

    // The show/hide toggle's visible text is "Show", but 2.5.3 wants the
    // accessible name to start with it -- hence the aria-label IR-204 added.
    expect(screen.getByRole("button", { name: "Show password" })).toBeInTheDocument();
  });

  it("puts nothing in the password field that looks like a saved password, and names no institution in the email's (IR-1093)", () => {
    renderScreen(<LoginPage />, { route: "/login" });

    expect(screen.getByLabelText("Password")).not.toHaveAttribute("placeholder");
    const placeholder = screen.getByRole("textbox", { name: "Email address" }).getAttribute("placeholder") ?? "";
    expect(placeholder).not.toMatch(/cit|cebu|institute/i);
  });

  it("toggles the password's visibility and announces which state it is in (IR-1093)", async () => {
    const user = userEvent.setup();
    renderScreen(<LoginPage />, { route: "/login" });

    expect(screen.getByLabelText("Password")).toHaveAttribute("type", "password");
    await user.click(screen.getByRole("button", { name: "Show password" }));

    expect(screen.getByLabelText("Password")).toHaveAttribute("type", "text");
    expect(screen.getByRole("button", { name: "Hide password" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Show password" })).not.toBeInTheDocument();
  });

  it("reaches a validation error as the field's accessible description", async () => {
    const user = userEvent.setup();
    renderScreen(<LoginPage />, { route: "/login" });

    await user.click(screen.getByRole("button", { name: "Sign in" }));

    // The assertion that matters: not "the text appears somewhere on screen",
    // but "the text is announced *for this field*". A message rendered next to
    // an input it is not associated with reads, to a screen reader user, as an
    // unexplained error on a field they cannot identify.
    await waitFor(() => {
      expect(screen.getByRole("textbox", { name: "Email address" })).toHaveAccessibleDescription(
        "Email is required.",
      );
    });

    expect(screen.getByLabelText("Password")).toHaveAccessibleDescription("Password is required.");
  });

  it("marks the invalid fields as invalid, not merely red", async () => {
    const user = userEvent.setup();
    renderScreen(<LoginPage />, { route: "/login" });

    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => {
      expect(screen.getByRole("textbox", { name: "Email address" })).toBeInvalid();
    });
    expect(screen.getByLabelText("Password")).toBeInvalid();
  });

  it("has no serious or critical accessibility violations", async () => {
    const { container } = renderScreen(<LoginPage />, { route: "/login" });

    await expectNoBlockingA11yViolations(container);
  });
});

/**
 * The Dossier frame (IR-706; IR-704 stories 1-5, 12, 58).
 *
 * The visible headline is the page's one `<h1>` (IR-1093); the masthead above
 * it carries both logos, so the page still says whose system this is.
 */
describe("the frame sign in opens in", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("makes the visible headline the page's only top-level heading (IR-1093)", () => {
    renderScreen(<LoginPage />, { route: "/login" });

    const [headline, ...others] = screen.getAllByRole("heading", { level: 1 });
    expect(others).toEqual([]);
    expect(headline).toHaveAccessibleName("Your research has a place.");
    expect(screen.getByRole("heading", { level: 2, name: "Welcome back" })).toBeInTheDocument();
  });

  it("still names IRIS and the pilot institution in the masthead (IR-211)", () => {
    renderScreen(<LoginPage />, { route: "/login" });

    const header = screen.getByRole("banner");
    expect(within(header).getByText("IRIS")).toBeInTheDocument();
    expect(within(header).getByRole("img", { name: /Cebu Institute of Technology/ })).toBeInTheDocument();
    expect(within(header).queryByRole("heading")).not.toBeInTheDocument();
  });

  it("offers one Create an account link under the form and nothing in the masthead (IR-1281)", () => {
    renderScreen(<LoginPage />, { route: "/login" });

    const links = screen.getAllByRole("link", { name: "Create an account" });
    expect(links).toHaveLength(1);
    links.forEach((link) => expect(link).toHaveAttribute("href", "/signup"));
    const header = screen.getByRole("banner");
    expect(within(header).queryAllByRole("link")).toHaveLength(0);
    expect(screen.queryByRole("link", { name: "Help" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /sign up/i })).not.toBeInTheDocument();
  });

  it("labels the sheet with one Sign in tab that is not a control", () => {
    renderScreen(<LoginPage />, { route: "/login" });

    const tab = screen.getAllByText("Sign in").find((el) => el.tagName === "SPAN" && el.className.includes("entry-label"));
    expect(tab).toBeInTheDocument();
    expect(screen.queryByRole("tab")).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Sign in" })).not.toBeInTheDocument();
  });

  it("says what IRIS is in one plain sentence under the headline, naming no institution (IR-768)", () => {
    renderScreen(<LoginPage />, { route: "/login" });

    expect(screen.getByText(/Your research has/)).toHaveTextContent("Your research has a place.");
    expect(screen.getByText(/^IRIS brings research submission, review, approval, and discovery/)).toBeInTheDocument();
    expect(document.body).not.toHaveTextContent(/CIT-U/);
  });

  it("opens privacy and terms from the footer without clearing sign-in details", async () => {
    const user = userEvent.setup();
    renderScreen(<LoginPage />, { route: "/login" });

    const footer = screen.getByRole("contentinfo");
    expect(footer).toHaveTextContent("© 2026 IRIS · Intelligent Research and IP System");
    expect(footer).not.toHaveTextContent(/Pilot institution/);
    await user.type(screen.getByRole("textbox", { name: "Email address" }), "reader@example.edu");
    // The server's current notice, not text kept in the frontend (IR-800).
    vi.spyOn(noticeApi, "current").mockResolvedValue({
      data: { version: 4, text: "What IRIS keeps\nYour name.", published_at: "2026-11-02T08:00:00Z" },
    } as never);
    await user.click(within(footer).getByRole("link", { name: "Data privacy" }));
    const privacy = screen.getByRole("dialog", { name: "Data privacy" });
    expect(await within(privacy).findByText(/^What IRIS keeps/)).toHaveTextContent("What IRIS keeps Your name.");
    expect(privacy).toHaveTextContent("Version 4 · published Nov 2, 2026");
    await user.keyboard("{Escape}");
    expect(within(footer).getByRole("link", { name: "Data privacy" })).toHaveFocus();
    await user.click(within(footer).getByRole("link", { name: "Terms" }));
    const terms = screen.getByRole("dialog", { name: "Terms" });
    expect(terms).toHaveTextContent(/pending institutional review/i);
    // One X closes it; there is no second close button (IR-1364).
    expect(within(terms).getAllByRole("button")).toHaveLength(1);
    await user.click(within(terms).getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Email address" })).toHaveValue("reader@example.edu");
  });

  it("says a failed sign-in in a dialog in front of the form, and only marks the fields (IR-1303)", async () => {
    vi.spyOn(authApi, "login").mockRejectedValueOnce(
      Object.assign(new Error("Request failed with status code 401"), {
        isAxiosError: true,
        response: { status: 401, data: { detail: "Invalid credentials." }, headers: {} },
      }),
    );
    const user = userEvent.setup();
    const { container } = renderScreen(<LoginPage />, { route: "/login" });

    await user.type(screen.getByRole("textbox", { name: "Email address" }), "student@cit.edu");
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    const dialog = await screen.findByRole("alertdialog", { name: "Invalid email or password" });
    expect(dialog).toHaveAccessibleDescription(/check your credentials/);
    // Nothing is added inside the page, so the form does not move. The dialog
    // is the one thing that speaks; the fields say nothing. `aria-live` has no
    // role to query by, so live regions are read as attributes -- still the
    // accessible tree, never a class or test id.
    expect(container.ownerDocument.querySelectorAll('[role="alert"], [role="status"], [aria-live]')).toHaveLength(0);
    const email = screen.getByRole("textbox", { name: "Email address" });
    expect(email).toBeInvalid();
    expect(email).not.toHaveAccessibleDescription();
    expect(screen.getByLabelText("Password")).toBeInvalid();
    expect(screen.getByLabelText("Password")).not.toHaveAccessibleDescription();
  });

  it("returns to the password on Close, with both fields still marked wrong (IR-1303)", async () => {
    vi.spyOn(HTMLElement.prototype, "getClientRects").mockReturnValue([{}] as unknown as DOMRectList);
    vi.spyOn(authApi, "login").mockRejectedValueOnce(
      Object.assign(new Error("Request failed with status code 401"), {
        isAxiosError: true,
        response: { status: 401, data: { detail: "Invalid credentials." }, headers: {} },
      }),
    );
    const user = userEvent.setup();
    renderScreen(<LoginPage />, { route: "/login" });

    await user.type(screen.getByRole("textbox", { name: "Email address" }), "student@cit.edu");
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await screen.findByRole("alertdialog");
    await user.click(screen.getByRole("button", { name: "Close" }));

    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toHaveFocus();
    expect(screen.getByRole("textbox", { name: "Email address" })).toBeInvalid();
    expect(screen.getByLabelText("Password")).toBeInvalid();
  });
});

/**
 * Where a successful sign-in lands (IR-236).
 *
 * The destination is the whole point of the ticket, and it is also the one
 * piece of this screen that takes an instruction from outside the code. Both
 * halves are pinned: it goes where it was asked, and it refuses to be told to
 * go somewhere off-origin.
 */
describe("where the login screen sends you", () => {
  const KTTO_USER = makeUser();

  /**
   * The landing page this user gets by default. Read from `landing.ts`
   * rather than hardcoded, so these tests assert "fell back to the existing
   * default" -- which is the acceptance criterion -- instead of quietly
   * becoming a second, competing definition of where KTTO lands.
   */
  const ROLE_DEFAULT = landingPathFor(KTTO_USER);

  function acceptAnyPassword() {
    return vi.spyOn(authApi, "login").mockResolvedValue({
      data: { access: "access-token", remembered: false, user: KTTO_USER },
    } as Awaited<ReturnType<typeof authApi.login>>);
  }

  /** Renders the landing page's own path so the test can read where it ended up. */
  function LandedOn() {
    const location = useLocation();
    return <h1>{`landed on ${location.pathname}${location.search}${location.hash}`}</h1>;
  }

  function renderLoginAt(route: string, state?: unknown) {
    return renderScreen(
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="*" element={<LandedOn />} />
      </Routes>,
      { route, state },
    );
  }

  /** Close the signed-out dialog the way a person does, with its own button (IR-1197). */
  async function closeSignedOutDialog() {
    await userEvent.setup().click(screen.getByRole("button", { name: "Sign in again" }));
  }

  async function signIn() {
    const user = userEvent.setup();
    await user.type(screen.getByRole("textbox", { name: "Email address" }), "ktto@cit.edu");
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
  }

  afterEach(() => {
    useAuthStore.setState({
      user: null,
      accessToken: null,
      isAuthenticated: false,
    });
  });

  it("honours the destination the guard passed it", async () => {
    acceptAnyPassword();
    renderLoginAt("/login", { from: "/review/12/evaluate" });

    await signIn();

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: "landed on /review/12/evaluate" }),
      ).toBeInTheDocument();
    });
  });

  it("skips a saved page this account's role may not open, and lands on its own home page (IR-1207)", async () => {
    // The page an RDCO account was on when it signed out. A KTTO account
    // signing in next must not be sent to "this page is not for you".
    acceptAnyPassword();
    renderLoginAt("/login", { from: "/rdco/users" });

    await signIn();

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: `landed on ${ROLE_DEFAULT}` })).toBeInTheDocument();
    });
    expect(screen.queryByRole("heading", { name: /rdco/ })).not.toBeInTheDocument();
  });

  it("still follows a saved page the role may open, after a real sign-in (IR-1207)", async () => {
    acceptAnyPassword();
    renderLoginAt("/login", { from: "/review?status=pending" });

    await signIn();

    expect(await screen.findByRole("heading", { name: "landed on /review?status=pending" })).toBeInTheDocument();
  });

  it("lets Django staff with no IRIS role return anywhere, as the route guard does (IR-1207)", async () => {
    const staff = makeUser({ role: null, role_name: null, is_staff: true });
    vi.spyOn(authApi, "login").mockResolvedValue({
      data: { access: "access-token", remembered: false, user: staff },
    } as Awaited<ReturnType<typeof authApi.login>>);
    renderLoginAt("/login", { from: "/rdco/users" });

    await signIn();

    expect(await screen.findByRole("heading", { name: "landed on /rdco/users" })).toBeInTheDocument();
  });

  it("skips a page the role may not open in the query string as well (IR-1207)", async () => {
    acceptAnyPassword();
    renderLoginAt("/login?next=%2Fadmin%2Faudit");

    await signIn();

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: `landed on ${ROLE_DEFAULT}` })).toBeInTheDocument();
    });
  });

  it("sends someone already signed in straight to their home page, without the form (IR-1215)", async () => {
    useAuthStore.setState({ user: KTTO_USER, accessToken: "access-token", isAuthenticated: true });
    renderLoginAt("/login");

    expect(await screen.findByRole("heading", { name: `landed on ${ROLE_DEFAULT}` })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Sign in" })).not.toBeInTheDocument();
  });

  it("sends someone already signed in to the page they asked for, when their role may open it (IR-1215)", async () => {
    useAuthStore.setState({ user: KTTO_USER, accessToken: "access-token", isAuthenticated: true });
    renderLoginAt("/login?next=%2Frecords%2F42");

    expect(await screen.findByRole("heading", { name: "landed on /records/42" })).toBeInTheDocument();
  });

  it("still shows the form to someone whose session has ended (IR-1215)", () => {
    useAuthStore.setState({ user: null, accessToken: null, isAuthenticated: false });
    renderLoginAt("/login");

    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
  });

  it("shows the form when the silent refresh on load fails, and does not redirect (IR-1215)", async () => {
    // The real restore path: the browser's cookie, which the server now refuses.
    vi.spyOn(authApi, "refreshToken").mockRejectedValue({ response: { status: 401, data: {} } });
    await useAuthStore.getState().hydrateAuth();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);

    renderLoginAt("/login");

    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /landed on/ })).not.toBeInTheDocument();
  });

  it("still shows why a password change signed someone out, with the redirect in place (IR-1215)", () => {
    // Settings signs the person out before it sends them here, so the store is
    // signed out and the dialog, not the redirect, is what they see.
    renderLoginAt("/login", { reason: "password_changed" });

    expect(screen.getByRole("dialog", { name: "Password Changed" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /landed on/ })).not.toBeInTheDocument();
  });

  it("sends Keep me signed in only when it is ticked, and remembers the answer (ADR-072)", async () => {
    const login = acceptAnyPassword();
    renderLoginAt("/login");

    const box = screen.getByRole("checkbox", { name: "Keep me signed in for 30 days" });
    expect(box).not.toBeChecked();
    await userEvent.setup().click(box);
    await signIn();

    await waitFor(() => expect(login).toHaveBeenCalled());
    expect(login.mock.calls[0][0]).toMatchObject({ remember: true });
  });

  it("leaves Keep me signed in off unless someone ticks it (ADR-072)", async () => {
    const login = acceptAnyPassword();
    renderLoginAt("/login");

    await signIn();

    await waitFor(() => expect(login).toHaveBeenCalled());
    expect(login.mock.calls[0][0]).toMatchObject({ remember: false });
  });

  it("honours a destination that survived a full page load in the query string", async () => {
    // The idle-timeout path is a `window.location` assignment, so router state
    // is gone by the time the login screen mounts. `?next=` is how the
    // destination gets across (`lib/authSession.ts`).
    acceptAnyPassword();
    renderLoginAt("/login?reason=session_expired&next=%2Frecords%2F42");

    await closeSignedOutDialog();
    await signIn();

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "landed on /records/42" })).toBeInTheDocument();
    });
  });

  it("falls back to the role's landing page when no destination was supplied", async () => {
    acceptAnyPassword();
    renderLoginAt("/login");

    await signIn();

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: `landed on ${ROLE_DEFAULT}` }),
      ).toBeInTheDocument();
    });
  });

  /**
   * Landing on the role default is necessary evidence but not sufficient: the
   * default is where a visitor with *no* destination goes too, so on its own
   * that assertion would still pass if the whole feature were deleted. The
   * second assertion is the discriminating one -- it says the hostile value was
   * not followed, rather than merely that something else happened.
   */
  async function expectHostileDestinationRefused() {
    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: `landed on ${ROLE_DEFAULT}` }),
      ).toBeInTheDocument();
    });
    expect(screen.queryByRole("heading", { name: /evil\.example/ })).not.toBeInTheDocument();
  }

  it("refuses an off-origin destination and uses the default instead", async () => {
    acceptAnyPassword();
    renderLoginAt("/login", { from: "https://evil.example/harvest" });

    await signIn();

    await expectHostileDestinationRefused();
  });

  it("refuses a protocol-relative destination in the query string", async () => {
    acceptAnyPassword();
    renderLoginAt("/login?next=%2F%2Fevil.example%2Fharvest");

    await signIn();

    await expectHostileDestinationRefused();
  });

  it("refuses a destination that assembles itself out of dot segments", async () => {
    // `/..//evil.example` resolves to the pathname `//evil.example`, which is
    // protocol-relative even though the string it arrived as was not.
    acceptAnyPassword();
    renderLoginAt("/login", { from: "/..//evil.example/harvest" });

    await signIn();

    await expectHostileDestinationRefused();
  });

  it("returns to the page a lost session was on, with the session-ended message shown (IR-1081)", async () => {
    // What the route guard hands over after a reload whose stored session could
    // not be restored: the reason, the lost-session code and the page asked for.
    acceptAnyPassword();
    renderLoginAt("/login", {
      reason: "session_expired",
      code: "session_lost",
      from: "/review/12/evaluate?status=pending",
    });

    expect(screen.getByRole("dialog", { name: "Session Ended" })).toHaveTextContent(
      "Your session ended. Sign in to continue where you were.",
    );

    await closeSignedOutDialog();
    await signIn();

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: "landed on /review/12/evaluate?status=pending" }),
      ).toBeInTheDocument();
    });
  });

  it("keeps the destination when the session-ended dialog is closed first", async () => {
    // `dismissSignedOutNotice` navigates to clear the dialog's reason out of
    // router state. Reading the destination at submit time instead of on mount
    // would mean closing the dialog quietly threw the destination away.
    acceptAnyPassword();
    renderLoginAt("/login", { reason: "session_expired", from: "/review/12/evaluate" });

    await closeSignedOutDialog();
    await signIn();

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: "landed on /review/12/evaluate" }),
      ).toBeInTheDocument();
    });
  });

  /**
   * One device, two accounts, one after the other (IR-1242).
   *
   * These run the real route guard in front of a page every role may open,
   * because that is where the leak was: Help passed IR-1207's role check, so
   * the next account landed on the page the previous one left open.
   */
  describe("after another account on this device", () => {
    const RDCO_USER = makeUser({ id: 21, email: "rdco@cit.edu", role_name: ROLES.RDCO });

    function acceptPasswordFor(account: typeof KTTO_USER) {
      return vi.spyOn(authApi, "login").mockResolvedValue({
        data: { access: validToken(), remembered: false, user: account },
      } as Awaited<ReturnType<typeof authApi.login>>);
    }

    function renderAppAt(route: string) {
      return renderScreen(
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route element={<ProtectedRoute allowedRoles={[ROLES.KTTO, ROLES.RDCO]} />}>
            <Route path="/help" element={<h1>Help page</h1>} />
          </Route>
          <Route path="*" element={<LandedOn />} />
        </Routes>,
        { route },
      );
    }

    function signedInAs(account: typeof KTTO_USER) {
      useAuthStore.getState().login(account, validToken());
      useAuthStore.setState({ authReady: true });
    }

    afterEach(() => {
      sessionStorage.clear();
      useAuthStore.setState({ signedOut: false, authReady: false });
    });

    it("lands the next account on its own home page after a sign-out, not the page left open", async () => {
      vi.spyOn(authApi, "logout").mockResolvedValue({} as never);
      signedInAs(RDCO_USER);
      renderAppAt("/help");
      expect(screen.getByRole("heading", { name: "Help page" })).toBeInTheDocument();

      await act(() => useAuthStore.getState().signOut());
      acceptPasswordFor(KTTO_USER);
      await signIn();

      expect(await screen.findByRole("heading", { name: `landed on ${ROLE_DEFAULT}` })).toBeInTheDocument();
      expect(screen.queryByRole("heading", { name: "Help page" })).not.toBeInTheDocument();
    });

    it("lands the same account on its home page too after a sign-out", async () => {
      vi.spyOn(authApi, "logout").mockResolvedValue({} as never);
      signedInAs(KTTO_USER);
      renderAppAt("/help");

      await act(() => useAuthStore.getState().signOut());
      acceptPasswordFor(KTTO_USER);
      await signIn();

      expect(await screen.findByRole("heading", { name: `landed on ${ROLE_DEFAULT}` })).toBeInTheDocument();
    });

    it("returns the same account to the page its expired session was on", async () => {
      signedInAs(KTTO_USER);
      renderAppAt("/help");

      act(() => useAuthStore.setState({ accessToken: expiredToken() }));
      await closeSignedOutDialog();
      acceptPasswordFor(KTTO_USER);
      await signIn();

      expect(await screen.findByRole("heading", { name: "Help page" })).toBeInTheDocument();
    });

    it("sends a different account to its own home page when the last session expired", async () => {
      signedInAs(RDCO_USER);
      renderAppAt("/help");

      act(() => useAuthStore.setState({ accessToken: expiredToken() }));
      await closeSignedOutDialog();
      acceptPasswordFor(KTTO_USER);
      await signIn();

      expect(await screen.findByRole("heading", { name: `landed on ${ROLE_DEFAULT}` })).toBeInTheDocument();
    });

    it("sends a different account home from a page that survived a full page load in the query string", async () => {
      // The idle-timeout path reloads the page, so only this tab's storage
      // still knows whose session it was.
      rememberSessionAccount(RDCO_USER.id);
      acceptAnyPassword();
      renderLoginAt("/login?reason=session_expired&next=%2Frecords%2F42");

      await closeSignedOutDialog();
      await signIn();

      expect(await screen.findByRole("heading", { name: `landed on ${ROLE_DEFAULT}` })).toBeInTheDocument();
    });
  });
});

/**
 * What a failed sign-in says (IR-536, IR-200 defect 2).
 *
 * Before this, any failure without a JSON `detail` -- an nginx 502, a 500, a
 * dropped connection -- fell back to "Invalid email or password", and people
 * re-checked a password that was never wrong. One case per row of IR-536's
 * table, and the "can't be reached" cases are pinned to say nothing about the
 * email or password at all.
 */
describe("what a failed sign-in says", () => {
  /** The shape axios rejects with when the server answered. */
  function serverReplied(status: number, data: unknown) {
    return Object.assign(new Error(`Request failed with status code ${status}`), {
      isAxiosError: true,
      response: { status, data, headers: {} },
    });
  }

  /** The shape axios rejects with when nothing came back: offline, DNS, CORS. */
  function noResponse() {
    return Object.assign(new Error("Network Error"), { isAxiosError: true, request: {} });
  }

  function failSignInWith(...errors: unknown[]) {
    const spy = vi.spyOn(authApi, "login");
    for (const error of errors) spy.mockRejectedValueOnce(error);
    return spy;
  }

  async function signIn(user = userEvent.setup()) {
    await user.type(screen.getByRole("textbox", { name: "Email address" }), "student@cit.edu");
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    return user;
  }

  afterEach(() => {
    vi.restoreAllMocks();
    sessionStorage.clear();
  });

  it("says the credentials did not match on a 401", async () => {
    failSignInWith(serverReplied(401, { detail: "Invalid credentials." }));
    renderScreen(<LoginPage />, { route: "/login" });

    await signIn();

    expect(await screen.findByRole("alertdialog")).toHaveTextContent("Invalid email or password");
    expect(screen.getByRole("textbox", { name: "Email address" })).toBeInvalid();
  });

  it("says the credentials did not match when the server's detail says so", async () => {
    failSignInWith(serverReplied(400, { detail: "Invalid credentials." }));
    renderScreen(<LoginPage />, { route: "/login" });

    await signIn();

    expect(await screen.findByRole("alertdialog")).toHaveTextContent("Invalid email or password");
  });

  it("counts down truthfully to the lock", async () => {
    // LOGIN_FAILURE_LIMIT is 3, so the first miss leaves two, not "one more".
    failSignInWith(
      serverReplied(401, { detail: "Invalid credentials." }),
      serverReplied(401, { detail: "Invalid credentials." }),
    );
    renderScreen(<LoginPage />, { route: "/login" });

    const user = await signIn();
    expect(await screen.findByRole("alertdialog")).toHaveTextContent(
      "2 more failed attempts will lock your account.",
    );
    await user.click(screen.getByRole("button", { name: "Close" }));

    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await waitFor(() => {
      expect(screen.getByRole("alertdialog")).toHaveTextContent(
        "One more failed attempt will lock your account.",
      );
    });
  });

  it("asks for the email to be verified on a 403 'not verified'", async () => {
    failSignInWith(serverReplied(403, { detail: "Email not verified." }));
    renderScreen(<LoginPage />, { route: "/login" });

    await signIn();

    const alert = await screen.findByRole("alertdialog");
    expect(alert).toHaveTextContent("Email not verified");
    expect(alert).not.toHaveTextContent(/password/i);
    // ADR-045 §7: a resend, never "register again" (IR-643).
    expect(alert).not.toHaveTextContent(/register again/i);
    expect(within(alert).getByRole("link", { name: "resend verification email" }))
      .toHaveAttribute("href", "/verify-email/resend");
  });

  it("opens the account-locked dialog on a 403 'locked', as before", async () => {
    failSignInWith(serverReplied(403, { detail: "Account is locked." }));
    renderScreen(<LoginPage />, { route: "/login" });

    await signIn();

    expect(await screen.findByRole("dialog", { name: "Account Locked" })).toBeInTheDocument();
  });

  it("opens the account-locked dialog on django-axes' plain-text 429", async () => {
    // The server-side lock (AXES_FAILURE_LIMIT) answers in text, not JSON, so
    // it has no `detail`. It must still read as a lock, not as an outage --
    // and a fresh tab, with no client-side count, meets it first.
    failSignInWith(
      serverReplied(
        429,
        "Account locked: too many login attempts. Contact an admin to unlock your account.",
      ),
    );
    renderScreen(<LoginPage />, { route: "/login" });

    await signIn();

    expect(await screen.findByRole("dialog", { name: "Account Locked" })).toBeInTheDocument();
  });

  describe.each([
    ["no response at all", noResponse()],
    ["a 502 with an HTML body", serverReplied(502, "<html><body>502 Bad Gateway</body></html>")],
    ["a 500 with a JSON body that has no detail", serverReplied(500, { error: "boom" })],
    ["a 503 that does carry a detail", serverReplied(503, { detail: "Service unavailable." })],
    ["a 404 from the proxy with no JSON detail", serverReplied(404, "Not Found")],
  ])("on %s", (_label, error) => {
    it("says IRIS can't be reached, and nothing about the email or password", async () => {
      failSignInWith(error);
      renderScreen(<LoginPage />, { route: "/login" });

      await signIn();

      const alert = await screen.findByRole("alertdialog");
      expect(alert).toHaveTextContent("IRIS can't be reached right now");
      expect(alert).not.toHaveTextContent(/email|password|credential/i);
      // The fields were never judged, so they are not marked wrong either.
      expect(screen.getByRole("textbox", { name: "Email address" })).not.toBeInvalid();
      expect(screen.getByLabelText("Password")).not.toBeInvalid();
    });
  });

  it("never locks the account because the server was down", async () => {
    // The lock counts rejected credentials. An outage rejected nothing.
    failSignInWith(noResponse(), noResponse(), noResponse());
    renderScreen(<LoginPage />, { route: "/login" });

    const user = await signIn();
    await screen.findByRole("alertdialog");
    await user.click(screen.getByRole("button", { name: "Close" }));
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await screen.findByRole("alertdialog");
    await user.click(screen.getByRole("button", { name: "Close" }));
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledTimes(3);
    });
    expect(screen.queryByRole("dialog", { name: "Account Locked" })).not.toBeInTheDocument();
    expect(screen.getByRole("alertdialog")).toHaveTextContent("IRIS can't be reached right now");
  });

  it("says 'Unable to sign in' with the server's detail for anything else", async () => {
    failSignInWith(serverReplied(400, { detail: "This sign-in could not be read." }));
    renderScreen(<LoginPage />, { route: "/login" });

    await signIn();

    const alert = await screen.findByRole("alertdialog");
    expect(alert).toHaveTextContent("Unable to sign in");
    expect(alert).toHaveTextContent("This sign-in could not be read.");
  });

  it("says how long to wait when the rate limit answers (IR-661)", async () => {
    failSignInWith(
      serverReplied(429, { detail: "Request was throttled. Expected available in 1800 seconds." }),
    );
    renderScreen(<LoginPage />, { route: "/login" });

    await signIn();

    const alert = await screen.findByRole("alertdialog");
    expect(alert).toHaveTextContent("Too many requests");
    expect(alert).toHaveTextContent("about 30 minutes");
    expect(alert).not.toHaveTextContent("throttled");
  });

  it("never locks the account because the rate limit answered (IR-661)", async () => {
    // A campus shares one address, so a throttle says nothing about this password.
    const throttled = () => serverReplied(429, { detail: "Request was throttled. Expected available in 30 seconds." });
    failSignInWith(throttled(), throttled(), throttled());
    renderScreen(<LoginPage />, { route: "/login" });

    const user = await signIn();
    await screen.findByRole("alertdialog");
    await user.click(screen.getByRole("button", { name: "Close" }));
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await screen.findByRole("alertdialog");
    await user.click(screen.getByRole("button", { name: "Close" }));
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledTimes(3);
    });
    expect(screen.queryByRole("dialog", { name: "Account Locked" })).not.toBeInTheDocument();
    expect(screen.getByRole("alertdialog")).toHaveTextContent("Too many requests");
  });

  it("has no serious or critical accessibility violations while an error shows", async () => {
    failSignInWith(noResponse());
    const { container } = renderScreen(<LoginPage />, { route: "/login" });

    await signIn();
    await screen.findByRole("alertdialog");

    await expectNoBlockingA11yViolations(container);
  });

  /**
   * Which lock it is, and when it lifts (IR-555). The dialog used to say "try
   * again in 15:00" for every lock. axes lifts after its own cool-off, and
   * RDCO's manual lock never lifts on its own, so the dialog now counts down
   * only to a time the server gave it.
   */
  describe("the locked dialog", () => {
    it("moves focus inside, traps Tab, and returns focus when Escape closes it", async () => {
      // jsdom has no layout; report a visible rect for the browser focus trap.
      vi.spyOn(HTMLElement.prototype, "getClientRects").mockReturnValue([{}] as unknown as DOMRectList);
      failSignInWith(serverReplied(403, { detail: "Account is locked.", code: "locked_by_admin" }));
      renderScreen(<LoginPage />, { route: "/login" });
      const user = await signIn();
      const dialog = await screen.findByRole("dialog", { name: "Account Locked" });

      const close = screen.getByRole("button", { name: "Close" });
      // The panel, not the X, so no outline is drawn on open (IR-1364).
      expect(dialog).toHaveFocus();
      await user.tab();
      expect(close).toHaveFocus();
      await user.tab({ shift: true });
      expect(close).toHaveFocus();
      await user.keyboard("{Escape}");
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Sign in" })).toHaveFocus();
    });

    it("counts down to the server's unlock_at for an axes lockout", async () => {
      const unlockAt = new Date(Date.now() + 90_000).toISOString();
      failSignInWith(
        serverReplied(429, {
          detail: "Account locked: too many failed sign-in attempts.",
          code: "too_many_attempts",
          unlock_at: unlockAt,
        }),
      );
      renderScreen(<LoginPage />, { route: "/login" });

      await signIn();

      const dialog = await screen.findByRole("dialog", { name: "Account Locked" });
      expect(dialog).toHaveTextContent(/try again in 1:(29|30)/i);
    });

    it("says an administrator locked it and shows no countdown for an admin lock", async () => {
      failSignInWith(serverReplied(403, { detail: "Account is locked.", code: "locked_by_admin" }));
      renderScreen(<LoginPage />, { route: "/login" });

      await signIn();

      const dialog = await screen.findByRole("dialog", { name: "Account Locked" });
      expect(dialog).toHaveTextContent(/An administrator has locked this account/);
      expect(dialog).not.toHaveTextContent(/try again in|\d+:\d\d/i);
    });

    it("shows no countdown for the plain-text 429 an older server sends", async () => {
      failSignInWith(serverReplied(429, "Account locked: too many login attempts."));
      renderScreen(<LoginPage />, { route: "/login" });

      await signIn();

      const dialog = await screen.findByRole("dialog", { name: "Account Locked" });
      expect(dialog).toHaveTextContent(/too many failed sign-in attempts/i);
      expect(dialog).not.toHaveTextContent(/\d+:\d\d/);
    });

    it("keeps the browser's own 15-minute countdown for its own lock", async () => {
      failSignInWith(
        serverReplied(401, { detail: "Invalid credentials." }),
        serverReplied(401, { detail: "Invalid credentials." }),
        serverReplied(401, { detail: "Invalid credentials." }),
      );
      renderScreen(<LoginPage />, { route: "/login" });

      const user = await signIn();
      await screen.findByRole("alertdialog");
      await user.click(screen.getByRole("button", { name: "Close" }));
      await user.click(screen.getByRole("button", { name: "Sign in" }));
      await screen.findByText(/2 of 3/);
      await user.click(screen.getByRole("button", { name: "Close" }));
      await user.click(screen.getByRole("button", { name: "Sign in" }));

      const dialog = await screen.findByRole("dialog", { name: "Account Locked" });
      expect(dialog).toHaveTextContent(/try again in (15:00|14:59)/i);
    });

    // Each reply is built when its test runs, not when the file is collected:
    // an unlock time fixed at collection had passed by the time a slow run
    // reached it, and the dialog had already closed itself (IR-1303).
    it.each([
      ["an axes lockout", () => serverReplied(429, { code: "too_many_attempts", detail: "Locked.", unlock_at: new Date(Date.now() + 60_000).toISOString() })],
      ["an RDCO lock", () => serverReplied(403, { detail: "Account is locked.", code: "locked_by_admin" })],
    ])("has no serious or critical accessibility violations for %s", async (_label, reply) => {
      failSignInWith(reply());
      const { container } = renderScreen(<LoginPage />, { route: "/login" });

      await signIn();
      await screen.findByRole("dialog", { name: "Account Locked" });

      await expectNoBlockingA11yViolations(container);
    });
  });
});

/**
 * "Forgot password?" (IR-536, then IR-642). IR-536 replaced a toast-only dead
 * end with a disclosure naming RDCO, because there was no self-service reset.
 * ADR-045 adds one, so the control is now a link to it; RDCO stays in the
 * recovery email and the confirmation as support guidance.
 */
describe("forgot password", () => {
  afterEach(() => {
    useUIStore.setState({ toasts: [] });
  });

  it("is a link to the self-service reset, reachable by keyboard", async () => {
    const user = userEvent.setup();
    renderScreen(
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/password/forgot" element={<p>forgot screen</p>} />
      </Routes>,
      { route: "/login" },
    );

    const link = screen.getByRole("link", { name: "Forgot password?" });
    expect(link).toHaveAttribute("href", "/password/forgot");
    expect(screen.queryByText(/no self-service password reset/i)).not.toBeInTheDocument();

    link.focus();
    await user.keyboard("{Enter}");
    expect(screen.getByText("forgot screen")).toBeInTheDocument();
    expect(useUIStore.getState().toasts).toHaveLength(0);
  });

  it("has no serious or critical accessibility violations", async () => {
    const { container } = renderScreen(<LoginPage />, { route: "/login" });
    await expectNoBlockingA11yViolations(container);
  });
});

/**
 * Why the session ended (IR-645).
 *
 * The server's refusal names a reason (`code`), and `lib/authSession.ts`
 * carries it across the full page load as `?code=`. Each reason has its own
 * message: someone who signed out in another tab must not be told they were
 * away too long. A missing or unknown code keeps the inactivity message, which
 * is what every sign-out said before.
 */
describe("why the session ended", () => {
  const cases = [
    { code: "session_idle", title: "Session Expired", text: /30 minutes of inactivity/ },
    { code: "session_ended", title: "Signed Out", text: /signed out of this session/ },
    { code: "account_locked", title: "Account Locked", text: /your account was locked/ },
    {
      code: "session_ended_password_changed",
      title: "Password Changed",
      text: /your password was changed on another device/,
    },
    { code: "session_ended_revoked", title: "Session Ended", text: /An administrator ended this session/ },
  ];

  it.each(cases)("says why for $code, in a dialog in front of the page (IR-1197)", async ({ code, title, text }) => {
    const { container } = renderScreen(<LoginPage />, {
      route: `/login?reason=session_expired&code=${code}`,
    });

    // Named by its title and described by its text, as a screen reader announces it.
    const dialog = screen.getByRole("dialog", { name: title });
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveAccessibleDescription(text);
    // In front of the page, not a box inside the sign-in card.
    expect(screen.getByRole("heading", { name: "Welcome back" }).closest("[role=dialog]")).toBeNull();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    // Focus starts inside it.
    expect(dialog).toContainElement(document.activeElement as HTMLElement);
    await expectNoBlockingA11yViolations(container);
  });

  it("gives every code a message of its own", () => {
    const shown = cases.map(({ code }) => {
      const { unmount } = renderScreen(<LoginPage />, {
        route: `/login?reason=session_expired&code=${code}`,
      });
      const text = screen.getByRole("dialog").textContent;
      unmount();
      return text;
    });
    expect(new Set(shown).size).toBe(cases.length);
  });

  it.each([
    { label: "no code", route: "/login?reason=session_expired" },
    { label: "an unknown code", route: "/login?reason=session_expired&code=token_not_valid" },
  ])("keeps the inactivity message for $label", ({ route }) => {
    renderScreen(<LoginPage />, { route });

    expect(screen.getByRole("dialog", { name: "Session Expired" })).toHaveTextContent(/30 minutes of inactivity/);
  });

  it("says the session ended, and that sign-in returns to the page, for a session lost on load (IR-1081)", () => {
    renderScreen(<LoginPage />, {
      route: "/login",
      state: { reason: "session_expired", code: "session_lost", from: "/review/12/evaluate" },
    });

    const dialog = screen.getByRole("dialog", { name: "Session Ended" });
    expect(dialog).toHaveTextContent("Your session ended. Sign in to continue where you were.");
    expect(dialog).not.toHaveTextContent(/30 minutes/);
  });

  it("reads the reason from router state as well as the address (IR-1081)", () => {
    renderScreen(<LoginPage />, {
      route: "/login",
      state: { reason: "session_expired", code: "session_ended_revoked" },
    });

    expect(screen.getByRole("dialog")).toHaveTextContent(/An administrator ended this session/);
  });

  it("closes with its button, clears the reason from the address and starts them on the email field", async () => {
    const user = userEvent.setup();
    renderScreen(
      <Routes>
        <Route path="/login" element={<><LoginPage /><AddressProbe /></>} />
      </Routes>,
      { route: "/login?reason=session_expired&code=session_ended" },
    );

    await user.click(screen.getByRole("button", { name: "Sign in again" }));

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    // Cleared, a reload shows no notice.
    expect(screen.getByRole("heading", { name: "address /login" })).toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole("textbox", { name: "Email address" })).toHaveFocus());
  });

  it("closes on Escape", async () => {
    const user = userEvent.setup();
    renderScreen(<LoginPage />, { route: "/login?reason=session_expired&code=session_idle" });

    await user.keyboard("{Escape}");

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});

/** After changing a password in Settings, every session ends (IR-642); why is a dialog too (IR-1197). */
describe("after a password change", () => {
  it("says so in a dialog, which closes", async () => {
    const user = userEvent.setup();
    const { container } = renderScreen(<LoginPage />, { route: "/login", state: { reason: "password_changed" } });

    const dialog = screen.getByRole("dialog", { name: "Password Changed" });
    expect(dialog).toHaveAccessibleDescription(/signed out on every device/);
    await expectNoBlockingA11yViolations(container);

    await user.click(within(dialog).getByRole("button", { name: "Sign in again" }));

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});

/** The address the router holds, so a test can see a query cleared. */
function AddressProbe() {
  const location = useLocation();
  return <h2>{`address ${location.pathname}${location.search}`}</h2>;
}
