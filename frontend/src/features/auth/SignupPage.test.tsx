/**
 * The register screen, asserted through the accessible tree (IR-539, IR-707).
 *
 * Before IR-539 no label on this screen was associated with its control, so
 * nine controls had no accessible name, every error was a paragraph tied to no
 * field, and the role choice was two buttons that announced no state. These
 * tests hold the repair: every query goes by role and name, or by label, as in
 * `LoginPage.test.tsx` -- a test that can find a control after its label
 * association breaks cannot catch the bug this file exists for.
 *
 * IR-707 split the one long form into three steps in the Dossier frame, so the
 * tests walk the steps the way a registrant does. Validation messages and the
 * register request were left alone on purpose, so they stay pinned below.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { useLocation } from "react-router-dom";

import { accountsApi } from "@/api/accounts";
import { authApi } from "@/api/auth";
import { noticeApi } from "@/api/notice";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, waitFor, within } from "@/test/render";

import SignupPage from "./SignupPage";

type User = ReturnType<typeof userEvent.setup>;

const page = <T,>(results: T[]) => ({ data: { count: results.length, next: null, previous: null, results } });

const COLLEGES = [
  { id: 1, name: "College of Computer Studies", code: "CCS" },
  { id: 2, name: "College of Engineering and Architecture", code: "CEA" },
];
const DEPARTMENTS = [
  { id: 10, name: "Computer Science", college: 1 },
  { id: 11, name: "Information Technology", college: 1 },
  { id: 20, name: "Civil Engineering", college: 2 },
];
const COURSES = [
  { id: 100, name: "BS Computer Science", department: 10 },
  { id: 110, name: "BS Information Technology", department: 11 },
  { id: 200, name: "BS Civil Engineering", department: 20 },
];

/** Shows the router's location key, which changes on any navigation, even to the same path. */
function LocationProbe() {
  const location = useLocation();
  return <output aria-label="Router location">{`${location.pathname}#${location.key}`}</output>;
}

/** The server's current data notice (ADR-054, IR-790), as `GET /auth/notice/` sends it. */
// The server sends the whole notice as `text`, and that is what is shown (IR-800).
const NOTICE = {
  version: 3,
  text: "IRIS data notice\n\nWhat IRIS keeps\nYour name and CIT-U email.\nYour college and program.\n\nWho sees it\n- RDCO staff\n- The System Admin",
  published_at: "2026-11-01T08:00:00Z",
};

function stubNotice(notice = NOTICE) {
  return vi.spyOn(noticeApi, "current").mockResolvedValue({ data: notice } as never);
}

function stubOptions(emailDomains = ["cit.edu", "cit-u.edu.ph"]) {
  stubNotice();
  vi.spyOn(authApi, "registrationPolicy").mockResolvedValue({ data: { email_domains: emailDomains } } as never);
  vi.spyOn(accountsApi, "colleges").mockResolvedValue(page(COLLEGES) as never);
  vi.spyOn(accountsApi, "departments").mockResolvedValue(page(DEPARTMENTS) as never);
  vi.spyOn(accountsApi, "courses").mockResolvedValue(page(COURSES) as never);
}

function renderSignup(emailDomains?: string[]) {
  stubOptions(emailDomains);
  return renderScreen(<><SignupPage /><LocationProbe /></>, { route: "/signup" });
}

const steps = () => screen.getByRole("navigation", { name: "Registration steps" });
const tab = (name: RegExp) => within(steps()).getByRole("link", { name });
const currentStep = (name: RegExp) => {
  const current = within(steps()).getByRole("listitem", { current: "step" });
  expect(current).toHaveTextContent(name);
  return current;
};
const stepHeading = () => screen.getByRole("heading", { level: 3, name: /^Step \d of 3/ });

const firstName = () => screen.getByRole("textbox", { name: "First name" });
const lastName  = () => screen.getByRole("textbox", { name: "Last name" });
const email     = () => screen.getByRole("textbox", { name: "Institutional email" });
const college   = () => screen.getByRole("combobox", { name: "College" });
const program   = () => screen.getByRole("combobox", { name: "Program" });
const department = () => screen.getByRole("combobox", { name: "Department" });
/** The agreement box's name refers to the data notice (IR-540, IR-790). */
const CONSENT = /I have read the data notice/;
/** The AI question, a required Yes or No with neither preselected (ADR-054 decision 1). */
const aiQuestion = () => screen.getByRole("group", { name: "May AI use your papers?" });

/** The options are loaded once the college select is enabled. */
async function optionsLoaded() {
  await waitFor(() => expect(college()).toBeEnabled());
}

function acceptRegistration() {
  return vi.spyOn(authApi, "register").mockResolvedValue({ data: {} } as never);
}

async function fillIdentity(user: User, role: "Student" | "Adviser" = "Student") {
  if (role === "Adviser") await user.click(screen.getByRole("radio", { name: "Adviser" }));
  await user.type(firstName(), " Juan ");
  await user.type(lastName(), "Dela Cruz");
  await user.type(email(), "juan@cit.edu");
  await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
}

async function fillAffiliation(user: User, role: "Student" | "Adviser" = "Student") {
  await optionsLoaded();
  await user.selectOptions(college(), "College of Computer Studies");
  if (role === "Student") await user.selectOptions(program(), "BS Computer Science");
  else await user.selectOptions(department(), "Information Technology");
  await user.click(screen.getByRole("button", { name: "Continue to security" }));
}

async function finish(user: User) {
  await user.type(screen.getByLabelText("Password"), "IrisDemo123!");
  await user.type(screen.getByLabelText("Confirm password"), "IrisDemo123!");
  await user.click(screen.getByRole("checkbox", { name: CONSENT }));
  await user.click(within(aiQuestion()).getByRole("radio", { name: "No" }));
  await user.click(screen.getByRole("button", { name: "Register" }));
}

/** A complete registration, submitted with consent. */
async function submit(user: User, role: "Student" | "Adviser" = "Student") {
  await fillIdentity(user, role);
  await fillAffiliation(user, role);
  await finish(user);
}

/** Closes the dialog a refused registration opens, as a person would before going on (IR-1303). */
async function closeDialog(user: User) {
  await user.click(within(screen.getByRole("alertdialog")).getByRole("button", { name: "Close" }));
}

afterEach(() => {
  vi.restoreAllMocks();
});

// Each walk through the steps types key by key, which took close to the 15s
// default in the dev container, so the blocks get room rather than a flaky edge.
describe("the register steps", { timeout: 30_000 }, () => {
  it("shows configured domains and keeps an unsupported email on Identity", async () => {
    const user = userEvent.setup();
    renderSignup();
    await user.type(firstName(), "Ana");
    await user.type(lastName(), "Comer");
    await user.type(email(), "ana@cit.edu.evil.com");

    expect(screen.getByText("Use your institutional email address, ending in @cit.edu or @cit-u.edu.ph.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));

    expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");
    expect(email()).toHaveAccessibleDescription("Use your institutional email address, ending in @cit.edu or @cit-u.edu.ph.");
  });

  it("accepts a configured domain regardless of case", async () => {
    const user = userEvent.setup();
    renderSignup();
    await user.type(firstName(), "Ana");
    await user.type(lastName(), "Comer");
    await user.type(email(), "ana@CIT-U.EDU.PH");
    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));

    expect(stepHeading()).toHaveTextContent("Step 2 of 3 · Affiliation");
  });

  it("keeps the unrestricted development configuration", async () => {
    const user = userEvent.setup();
    renderSignup([]);
    await user.type(firstName(), "Ana");
    await user.type(lastName(), "Comer");
    await user.type(email(), "ana@example.invalid");

    expect(screen.getByText("Any email domain may be used.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));

    expect(stepHeading()).toHaveTextContent("Step 2 of 3 · Affiliation");
  });

  it("keeps the typed identity and offers a retry if the policy cannot load", async () => {
    const user = userEvent.setup();
    const policy = vi.spyOn(authApi, "registrationPolicy")
      .mockRejectedValueOnce(new Error("offline"))
      .mockResolvedValueOnce({ data: { email_domains: ["cit.edu"] } } as never);
    renderSignup();
    await user.type(firstName(), "Ana");
    await user.type(lastName(), "Comer");
    await user.type(email(), "ana@cit.edu");
    const retry = await screen.findByRole("button", { name: "Try again" });
    expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");
    await user.click(retry);

    await waitFor(() => expect(screen.queryByRole("button", { name: "Try again" })).not.toBeInTheDocument());
    expect(firstName()).toHaveValue("Ana");
    expect(lastName()).toHaveValue("Comer");
    expect(email()).toHaveValue("ana@cit.edu");
    expect(policy).toHaveBeenCalledTimes(2);
  });

  it("offers one Sign in link and opens the policy dialogs without losing identity", async () => {
    const user = userEvent.setup();
    renderSignup();
    expect(screen.getAllByRole("link", { name: "Sign in" })).toHaveLength(1);
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute("href", "/login");
    await user.type(firstName(), "Rea");
    const footer = screen.getByRole("contentinfo");
    expect(footer).not.toHaveTextContent(/Pilot institution/);
    for (const name of ["Data privacy", "Terms"]) {
      await user.click(within(footer).getByRole("link", { name }));
      const dialog = screen.getByRole("dialog", { name });
      await expectNoBlockingA11yViolations(dialog);
      await user.keyboard("{Escape}");
      expect(firstName()).toHaveValue("Rea");
    }
  });

  it("opens on Identity in the folder, under the register headline", async () => {
    renderSignup();

    expect(screen.getByRole("heading", { level: 2, name: "Create an Account" })).toBeInTheDocument();
    expect(screen.getByText(/research identity\./)).toBeInTheDocument();
    expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");

    expect(currentStep(/Identity, current step$/)).toHaveAttribute("aria-current", "step");
    expect(within(steps()).queryByRole("link", { name: /^Identity, current step$/ })).not.toBeInTheDocument();
    expect(within(steps()).queryByRole("tab")).not.toBeInTheDocument();
    // No Help in the masthead, as on sign in (IR-1281).
    const header = screen.getByRole("banner");
    expect(within(header).queryAllByRole("link")).toHaveLength(0);
    expect(screen.queryByRole("link", { name: "Help" })).not.toBeInTheDocument();
    for (const name of [/^Affiliation, not started$/, /^Security & agreement, not started$/]) {
      expect(tab(name)).toHaveAttribute("aria-disabled", "true");
      expect(tab(name)).not.toHaveAttribute("href");
    }
  });

  it("starts with every field empty", async () => {
    renderSignup();

    for (const field of [firstName(), lastName(), email()]) {
      expect(field).toHaveValue("");
      // No sample name or address sits in a field as a placeholder either (IR-704 story 25).
      expect(field).not.toHaveAttribute("placeholder");
    }
  });

  it("names the role group, and reads the role as Adviser", async () => {
    renderSignup();

    const roles = screen.getByRole("radiogroup", { name: "I am registering as" });
    expect(within(roles).getByRole("radio", { name: "Student" })).toBeChecked();
    expect(within(roles).getByRole("radio", { name: "Adviser" })).not.toBeChecked();
    expect(screen.queryByText(/Faculty/)).not.toBeInTheDocument();
  });

  it("holds Continue back until the registration policy has loaded, so a click is never lost (IR-1417)", async () => {
    const user = userEvent.setup();
    stubOptions();
    let answerPolicy: (response: unknown) => void = () => undefined;
    vi.spyOn(authApi, "registrationPolicy").mockReturnValue(
      new Promise((resolve) => { answerPolicy = resolve; }) as never,
    );
    renderScreen(<><SignupPage /><LocationProbe /></>, { route: "/signup" });

    const forward = screen.getByRole("button", { name: "Continue to affiliation" });
    await user.type(firstName(), "Juan");
    await user.type(lastName(), "Dela Cruz");
    await user.type(email(), "juan@cit.edu");

    // While the policy is out the button is disabled, so the press does nothing
    // and the person (or a script) is not left on a step that ignored them.
    expect(forward).toBeDisabled();
    await user.click(forward);
    expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");

    answerPolicy({ data: { email_domains: ["cit.edu"] } });
    await waitFor(() => expect(forward).toBeEnabled());
    await user.click(forward);
    expect(stepHeading()).toHaveTextContent("Step 2 of 3 · Affiliation");
  });

  it("checks only Identity on Continue, with today's messages", async () => {
    const user = userEvent.setup();
    renderSignup();

    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));

    expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");
    expect(firstName()).toHaveAccessibleDescription("First name is required.");
    expect(lastName()).toHaveAccessibleDescription("Last name is required.");
    expect(firstName()).toHaveFocus();
    expect(email()).toHaveAccessibleDescription("Email is required.");
    expect(email()).toHaveAttribute("aria-invalid", "true");
    // Nothing from a step not yet seen is mentioned.
    expect(screen.queryByText("Please select your college.")).not.toBeInTheDocument();
    expect(screen.queryByText("Password is required.")).not.toBeInTheDocument();

    await user.type(email(), "not-an-email");
    expect(email()).toHaveAccessibleDescription("Enter a valid email address.");
  });

  it("moves focus to the step heading, and marks the finished step completed", async () => {
    const user = userEvent.setup();
    renderSignup();

    await fillIdentity(user);

    expect(stepHeading()).toHaveTextContent("Step 2 of 3 · Affiliation");
    expect(stepHeading()).toHaveFocus();
    expect(tab(/^Identity, completed$/)).toHaveAttribute("href", "/signup");
    expect(currentStep(/Affiliation, current step$/)).toHaveAttribute("aria-current", "step");
    expect(tab(/^Security & agreement, not started$/)).toHaveAttribute("aria-disabled", "true");
  });

  it("keeps every answer across Back, the tabs and Continue, without changing the URL", async () => {
    const user = userEvent.setup();
    renderSignup();
    const before = screen.getByRole("status", { name: "Router location" }).textContent;

    await fillIdentity(user);
    await fillAffiliation(user);
    expect(stepHeading()).toHaveTextContent("Step 3 of 3 · Security & agreement");
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");

    await user.click(screen.getByRole("button", { name: "Back" }));
    expect(stepHeading()).toHaveFocus();
    expect(college()).toHaveDisplayValue("College of Computer Studies");
    expect(program()).toHaveDisplayValue("BS Computer Science");

    await user.click(tab(/^Identity, completed$/));
    expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");
    expect(firstName()).toHaveValue(" Juan ");
    expect(email()).toHaveValue("juan@cit.edu");

    // Security is not finished (no confirmation, no consent), so its tab cannot be chosen.
    expect(tab(/^Security & agreement, not started$/)).toHaveAttribute("aria-disabled", "true");
    await user.click(tab(/^Affiliation, completed$/));
    await user.click(screen.getByRole("button", { name: "Continue to security" }));
    expect(screen.getByLabelText("Password")).toHaveValue("IrisDemo123!");

    expect(screen.getByRole("status", { name: "Router location" }).textContent).toBe(before);
  });

  it("cannot reach a step not started, by mouse or by keyboard", async () => {
    const user = userEvent.setup();
    renderSignup();

    await user.click(tab(/^Affiliation, not started$/));
    expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");

    // Tab from the start of the page never lands on a tab that is not a link to a step.
    const reached: Element[] = [];
    for (let i = 0; i < 6; i++) {
      await user.tab();
      reached.push(document.activeElement!);
    }
    expect(reached).not.toContain(tab(/^Affiliation, not started$/));
    expect(reached).not.toContain(tab(/^Security & agreement, not started$/));
    expect(reached).not.toContain(currentStep(/Identity, current step$/));
  });

  it("keeps the college, clears the program and says why when the role changes", async () => {
    const user = userEvent.setup();
    renderSignup();
    await fillIdentity(user);
    await fillAffiliation(user);

    await user.click(tab(/^Identity, completed$/));
    await user.click(screen.getByRole("radio", { name: "Adviser" }));

    // The Affiliation tab is not finished any more.
    expect(tab(/^Affiliation, not started$/)).toHaveAttribute("aria-disabled", "true");

    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
    const note = screen.getAllByRole("status").find((s) => /Your role changed/.test(s.textContent ?? ""));
    expect(note).toHaveTextContent("Your role changed to Adviser");
    expect(note).toHaveTextContent(/Choose a department/);
    expect(college()).toHaveDisplayValue("College of Computer Studies");
    expect(department()).toHaveValue("");
    expect(screen.queryByRole("combobox", { name: "Program" })).not.toBeInTheDocument();

    await user.selectOptions(department(), "Computer Science");
    expect(screen.queryByText("Your role changed to Adviser")).not.toBeInTheDocument();
  });

  it("cannot jump to a finished step past one a change has reopened", async () => {
    const user = userEvent.setup();
    renderSignup();
    await fillIdentity(user);
    await fillAffiliation(user);
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");
    await user.type(screen.getByLabelText("Confirm password"), "IrisDemo123!");
    await user.click(screen.getByRole("checkbox", { name: CONSENT }));
    await user.click(within(aiQuestion()).getByRole("radio", { name: "No" }));

    await user.click(tab(/^Identity, completed$/));
    expect(tab(/^Security & agreement, completed$/)).toHaveAttribute("href", "/signup");
    await user.click(screen.getByRole("radio", { name: "Adviser" }));

    // Security's answers still pass, but Affiliation now has no department.
    const security = tab(/^Security & agreement, not started$/);
    expect(security).toHaveAttribute("aria-disabled", "true");
    expect(security).not.toHaveAttribute("href");
    await user.click(security);
    expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");
  });

  it("marks each step's required fields as a state only, with no visible marker, and omits M.I.", async () => {
    const user = userEvent.setup();
    renderSignup();

    for (const field of [firstName(), lastName(), email()]) expect(field).toBeRequired();
    expect(screen.queryByRole("textbox", { name: "M.I." })).not.toBeInTheDocument();
    // IR-585: the app marks the optional field, never the required one, and
    // register has no optional field, so nothing is written beside any label.
    expect(screen.queryByText(/\((required|optional)\)/)).not.toBeInTheDocument();

    await fillIdentity(user);
    await optionsLoaded();
    expect(college()).toBeRequired();
    expect(program()).toBeRequired();
    expect(screen.queryByText(/\((required|optional)\)/)).not.toBeInTheDocument();

    await fillAffiliation(user);
    expect(screen.getByLabelText("Password")).toBeRequired();
    expect(screen.getByLabelText("Confirm password")).toBeRequired();
    expect(screen.queryByText(/\((required|optional)\)/)).not.toBeInTheDocument();
  });

  it("keeps each step's fields in their order, the forward action after them", async () => {
    const user = userEvent.setup();
    renderSignup();
    const inOrder = (els: Element[]) => {
      for (let i = 1; i < els.length; i++) {
        expect(els[i - 1].compareDocumentPosition(els[i]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      }
    };

    inOrder([
      screen.getByRole("radio", { name: "Student" }),
      firstName(), lastName(), email(),
      screen.getByRole("button", { name: "Continue to affiliation" }),
    ]);
    await fillIdentity(user);
    await optionsLoaded();
    inOrder([college(), program(), screen.getByRole("button", { name: "Continue to security" })]);
    await fillAffiliation(user);
    inOrder([
      screen.getByLabelText("Password"),
      screen.getByLabelText("Confirm password"),
      screen.getByRole("checkbox", { name: CONSENT }),
      aiQuestion(),
      screen.getByRole("button", { name: "Register" }),
    ]);
  });

  it("clears the program when the college changes, and reopens Affiliation", async () => {
    const user = userEvent.setup();
    renderSignup();
    await fillIdentity(user);
    await fillAffiliation(user);
    await user.click(tab(/^Affiliation, completed$/));

    await user.selectOptions(college(), "College of Engineering and Architecture");

    expect(program()).toHaveValue("");
    await user.click(tab(/^Identity, completed$/));
    expect(tab(/^Affiliation, not started$/)).toHaveAttribute("aria-disabled", "true");
  });

  it("narrows programs to the chosen college, grouped by department", async () => {
    const user = userEvent.setup();
    renderSignup();
    await fillIdentity(user);
    await optionsLoaded();

    expect(program()).toBeDisabled();
    await user.selectOptions(college(), "College of Computer Studies");

    expect(program()).toBeEnabled();
    const cs = within(program()).getByRole("group", { name: "Computer Science" });
    expect(within(cs).getByRole("option", { name: "BS Computer Science" })).toBeInTheDocument();
    expect(within(program()).queryByRole("option", { name: "BS Civil Engineering" })).not.toBeInTheDocument();
  });

  it("asks an Adviser for a department, narrowed to the college", async () => {
    const user = userEvent.setup();
    renderSignup();
    await fillIdentity(user, "Adviser");
    await optionsLoaded();
    await user.selectOptions(college(), "College of Computer Studies");

    expect(department()).toBeRequired();
    expect(within(department()).getByRole("option", { name: "Computer Science" })).toBeInTheDocument();
    expect(within(department()).queryByRole("option", { name: "Civil Engineering" })).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Continue to security" }));
    expect(department()).toHaveAccessibleDescription("Please select your department.");
  });

  it("moves between the roles with the arrow keys, as one group", async () => {
    const user = userEvent.setup();
    renderSignup();

    screen.getByRole("radio", { name: "Student" }).focus();
    await user.keyboard("{ArrowRight}");

    expect(screen.getByRole("radio", { name: "Adviser" })).toBeChecked();
  });

  it("has no serious or critical accessibility violations on any step", async () => {
    const user = userEvent.setup();
    const { container } = renderSignup();
    await expectNoBlockingA11yViolations(container);

    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
    await expectNoBlockingA11yViolations(container);

    await fillIdentity(user);
    await optionsLoaded();
    await expectNoBlockingA11yViolations(container);

    await fillAffiliation(user);
    await expectNoBlockingA11yViolations(container);
  });
});

describe("Security & agreement", { timeout: 30_000 }, () => {
  async function reachSecurity(user: User) {
    await fillIdentity(user);
    await fillAffiliation(user);
  }

  it("gives password feedback in words", async () => {
    const user = userEvent.setup();
    renderSignup();
    await reachSecurity(user);

    const password = screen.getByLabelText("Password");
    expect(password).toBeRequired();
    expect(password).toHaveAccessibleDescription("At least 12 characters");

    await user.type(password, "short");
    expect(password).toHaveAccessibleDescription("Password must be at least 12 characters.");

    expect(screen.getByText("Password strength: Too short")).toBeInTheDocument();

    await user.type(password, "-enough");
    expect(password).toHaveAccessibleDescription("At least 12 characters");
    expect(screen.getByText(/^Password strength: /)).not.toHaveTextContent("Too short");
    expect(password).not.toHaveAttribute("aria-invalid");

    const confirm = screen.getByLabelText("Confirm password");
    await user.type(confirm, "short-enougX");
    expect(confirm).toHaveAccessibleDescription("Passwords do not match.");
    await user.clear(confirm);
    await user.type(confirm, "short-enough");
    expect(confirm).toHaveAccessibleDescription("Passwords match");
  });

  it("shows and hides each password from a named toggle", async () => {
    const user = userEvent.setup();
    renderSignup();
    await reachSecurity(user);

    const password = screen.getByLabelText("Password");
    expect(password).toHaveAttribute("type", "password");
    await user.click(screen.getByRole("button", { name: "Show password" }));
    expect(password).toHaveAttribute("type", "text");
    await user.click(screen.getByRole("button", { name: "Hide password" }));
    expect(password).toHaveAttribute("type", "password");

    await user.click(screen.getByRole("button", { name: "Show confirmed password" }));
    expect(screen.getByLabelText("Confirm password")).toHaveAttribute("type", "text");
  });

  it("says what happens next before anything is sent", async () => {
    const user = userEvent.setup();
    renderSignup();
    await reachSecurity(user);

    const next = within(screen.getByRole("list", { name: "What happens next" })).getAllByRole("listitem");
    expect(next.map((s) => s.textContent)).toEqual([
      expect.stringMatching(/verify your email/i),
      expect.stringMatching(/An administrator reviews/),
    ]);
  });

  it("refuses Register without consent, on the checkbox itself", async () => {
    const user = userEvent.setup();
    const register = acceptRegistration();
    renderSignup();
    await reachSecurity(user);
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");
    await user.type(screen.getByLabelText("Confirm password"), "IrisDemo123!");

    const action = screen.getByRole("button", { name: "Register" });
    expect(action).toBeEnabled();
    await user.click(action);

    const consent = screen.getByRole("checkbox", { name: CONSENT });
    expect(consent).toHaveAttribute("aria-invalid", "true");
    expect(consent).toHaveFocus();
    expect(consent).toHaveAccessibleDescription("Agree to the data-privacy agreement to continue.");
    expect(aiQuestion()).toHaveAttribute("aria-invalid", "true");
    expect(aiQuestion()).toHaveAccessibleDescription(/Choose Yes or No/);
    expect(register).not.toHaveBeenCalled();

    await user.click(consent);
    expect(consent).not.toHaveAttribute("aria-invalid");
  });

  it("opens and closes the data notice from the keyboard, keeping what was typed", async () => {
    const user = userEvent.setup();
    renderSignup();
    await reachSecurity(user);
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");

    const notice = () => screen.getByRole("button", { name: "Read the data notice" });
    notice().focus();
    expect(notice()).toHaveAttribute("aria-expanded", "false");
    await user.keyboard("{Enter}");
    expect(notice()).toHaveAttribute("aria-expanded", "true");

    // The server's notice, its version and date, and its text as written (IR-790).
    const region = screen.getByRole("region", { name: "Read the data notice" });
    expect(within(region).getByRole("heading", { name: "Data notice" })).toBeInTheDocument();
    expect(region).toHaveTextContent("Version 3 · published Nov 1, 2026");
    expect(within(region).getByText(/^IRIS data notice/).textContent).toBe(NOTICE.text);

    await user.keyboard("{Enter}");
    expect(screen.queryByRole("region", { name: "Read the data notice" })).not.toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toHaveValue("IrisDemo123!");
    await expectNoBlockingA11yViolations(document.body);
  });

  it("lists exactly role, name, email, college and program under Check your details, never a password", async () => {
    const user = userEvent.setup();
    renderSignup();
    await reachSecurity(user);
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");
    await user.type(screen.getByLabelText("Confirm password"), "IrisDemo123!");

    const summary = screen.getByRole("region", { name: "Check your details" });
    const terms = within(summary).getAllByRole("term").map((t) => t.textContent);
    const values = within(summary).getAllByRole("definition").map((d) => d.textContent);
    expect(terms).toEqual(["Role", "Name", "Email", "College", "Program"]);
    expect(values).toEqual([
      expect.stringContaining("Student"),
      expect.stringContaining("Juan Dela Cruz"),
      expect.stringContaining("juan@cit.edu"),
      expect.stringContaining("College of Computer Studies"),
      expect.stringContaining("BS Computer Science"),
    ]);
    expect(summary).not.toHaveTextContent("IrisDemo123!");
    expect(summary).not.toHaveTextContent(/password/i);
  });

  it("names an Adviser's department in the summary instead of a program", async () => {
    const user = userEvent.setup();
    renderSignup();
    await fillIdentity(user, "Adviser");
    await fillAffiliation(user, "Adviser");

    const summary = screen.getByRole("region", { name: "Check your details" });
    expect(within(summary).getAllByRole("term").map((t) => t.textContent)).toEqual(
      ["Role", "Name", "Email", "College", "Department"],
    );
    expect(summary).toHaveTextContent("Adviser");
    expect(summary).toHaveTextContent("Information Technology");
  });

  it("takes each Change link to the step that owns the line, with its answers intact", async () => {
    const user = userEvent.setup();
    renderSignup();
    await reachSecurity(user);
    await user.type(screen.getByLabelText("Password"), "IrisDemo123!");
    const change = (what: string) =>
      within(screen.getByRole("region", { name: "Check your details" })).getByRole("link", { name: `Change ${what}` });

    for (const what of ["role", "name", "email"]) {
      await user.click(change(what));
      expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");
      expect(stepHeading()).toHaveFocus();
      expect(screen.getByRole("radio", { name: "Student" })).toBeChecked();
      expect(firstName()).toHaveValue(" Juan ");
      expect(email()).toHaveValue("juan@cit.edu");
      await user.click(tab(/^Affiliation, completed$/));
      await user.click(screen.getByRole("button", { name: "Continue to security" }));
    }

    for (const what of ["college", "program"]) {
      await user.click(change(what));
      expect(stepHeading()).toHaveTextContent("Step 2 of 3 · Affiliation");
      expect(college()).toHaveDisplayValue("College of Computer Studies");
      expect(program()).toHaveDisplayValue("BS Computer Science");
      await user.click(screen.getByRole("button", { name: "Continue to security" }));
    }
    expect(screen.getByLabelText("Password")).toHaveValue("IrisDemo123!");
  });

  it("reads heading, summary, passwords, consent, then Register", async () => {
    const user = userEvent.setup();
    const { container } = renderSignup();
    await reachSecurity(user);

    const order = [
      stepHeading(),
      screen.getByRole("region", { name: "Check your details" }),
      screen.getByLabelText("Password"),
      screen.getByLabelText("Confirm password"),
      screen.getByRole("checkbox", { name: CONSENT }),
      aiQuestion(),
      screen.getByRole("button", { name: "Register" }),
    ];
    for (let i = 1; i < order.length; i++) {
      expect(order[i - 1].compareDocumentPosition(order[i]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    }
    await expectNoBlockingA11yViolations(container);
  });

  it("links to no page that does not exist", async () => {
    const user = userEvent.setup();
    renderSignup();
    await reachSecurity(user);

    const dead = screen.queryAllByRole("link").filter((a) => a.getAttribute("href") === "#");
    expect(dead).toEqual([]);
  });

  it("asks Yes or No on AI with neither preselected, and says what each means (IR-790)", async () => {
    const user = userEvent.setup();
    renderSignup();
    await reachSecurity(user);

    const yes = within(aiQuestion()).getByRole("radio", { name: "Yes" });
    const no = within(aiQuestion()).getByRole("radio", { name: "No" });
    expect(yes).not.toBeChecked();
    expect(no).not.toBeChecked();
    expect(screen.getByRole("checkbox", { name: CONSENT })).not.toBeChecked();
    expect(no).toHaveAccessibleDescription(/account works normally.*Ask IRIS questions still go to AI companies/);
    expect(yes).toHaveAccessibleDescription(/embargo and the IP mark still apply/);
    expect(aiQuestion()).toHaveAccessibleDescription(/can't be recalled/);
  });

  it("shows a notice published meanwhile and asks for both answers again (IR-790)", async () => {
    const user = userEvent.setup();
    const newer = { ...NOTICE, version: 4, text: "IRIS data notice, revised" };
    const register = vi.spyOn(authApi, "register").mockRejectedValueOnce({
      response: { status: 409, data: { code: "notice_stale", notice: newer } },
    });
    renderSignup();
    await submit(user);

    await waitFor(() => expect(register).toHaveBeenCalledTimes(1));
    expect(await screen.findByRole("alertdialog", { name: "The data notice changed" }))
      .toHaveAccessibleDescription(/newer notice was published/);
    await closeDialog(user);
    const region = screen.getByRole("region", { name: "Read the data notice" });
    expect(within(region).getByText("IRIS data notice, revised")).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: CONSENT })).not.toBeChecked();
    expect(within(aiQuestion()).getByRole("radio", { name: "No" })).not.toBeChecked();

    register.mockResolvedValue({ data: {} } as never);
    await user.click(screen.getByRole("checkbox", { name: CONSENT }));
    await user.click(within(aiQuestion()).getByRole("radio", { name: "Yes" }));
    await user.click(screen.getByRole("button", { name: "Register" }));
    await waitFor(() => expect(register).toHaveBeenCalledTimes(2));
    expect(register.mock.calls[1][0]).toMatchObject({ notice_version: 4, ai_consent: true, agree_dpa: true });
  });

});

/**
 * What IR-539 did not change, and IR-707 did not either. The request and its
 * fields are pinned. Deliberate changes since IR-539: IR-540 added
 * `consent_given: true`, and IR-790 replaces it with the server notice's two
 * answers and its version (`agree_dpa`, `ai_consent`, `notice_version`), which
 * IR-789's serializer requires.
 * IR-857 deliberately removes middle_initial from the new-account payload.
 */
describe("what the register screen sends", { timeout: 30_000 }, () => {
  it("sends a Student's registration without a middle initial", async () => {
    const user = userEvent.setup();
    const register = acceptRegistration();
    renderSignup();

    await submit(user);

    await waitFor(() => expect(register).toHaveBeenCalledTimes(1));
    const payload = register.mock.calls[0][0];
    expect(payload).toEqual({
      email: "juan@cit.edu",
      first_name: "Juan",
      last_name: "Dela Cruz",
      password: "IrisDemo123!",
      confirm_password: "IrisDemo123!",
      agree_dpa: true,
      ai_consent: false,
      notice_version: 3,
      role_name: "Student",
      course_id: 100,
    });
    expect(Object.keys(payload)).toEqual([
      "email", "first_name", "last_name",
      "password", "confirm_password", "agree_dpa", "ai_consent", "notice_version", "role_name", "course_id",
    ]);
  });

  it("sends an Adviser's registration without a middle initial", async () => {
    const user = userEvent.setup();
    const register = acceptRegistration();
    renderSignup();

    await submit(user, "Adviser");

    await waitFor(() => expect(register).toHaveBeenCalledTimes(1));
    expect(register.mock.calls[0][0]).toEqual({
      email: "juan@cit.edu",
      first_name: "Juan",
      last_name: "Dela Cruz",
      password: "IrisDemo123!",
      confirm_password: "IrisDemo123!",
      agree_dpa: true,
      ai_consent: false,
      notice_version: 3,
      role_name: "Adviser",
      college_id: 1,
      department_id: 11,
    });
  });

  it("disables Register and says it is working, so a second press sends nothing", async () => {
    const user = userEvent.setup();
    let settle: (value: unknown) => void = () => {};
    const register = vi.spyOn(authApi, "register").mockReturnValue(
      new Promise((resolve) => { settle = resolve; }) as never,
    );
    renderSignup();
    await submit(user);

    const working = await screen.findByRole("button", { name: "Creating account…" });
    expect(working).toBeDisabled();
    await user.click(working);
    expect(register).toHaveBeenCalledTimes(1);

    settle({ data: {} });
    expect(await screen.findByRole("heading", { name: "Check your email" })).toBeInTheDocument();
  });

  it("writes nothing to localStorage or sessionStorage", async () => {
    const user = userEvent.setup();
    acceptRegistration();
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    renderSignup();

    await submit(user);
    await screen.findByRole("heading", { name: "Check your email" });

    expect(setItem).not.toHaveBeenCalled();
  });
});

/**
 * What happens after Register (IR-540), now inside the folder (IR-707).
 */
describe("the register screen's finish", { timeout: 30_000 }, () => {
  it("confirms in place, naming the exact address entered, with every tab completed and none clickable", async () => {
    const user = userEvent.setup();
    const register = acceptRegistration();
    const { container } = renderSignup();

    await submit(user);

    const confirmation = await screen.findByRole("heading", { level: 2, name: "Check your email" });
    expect(register).toHaveBeenCalledTimes(1);
    expect(confirmation).toHaveFocus();
    expect(screen.getByText("juan@cit.edu")).toBeInTheDocument();
    expect(screen.getByText(/An administrator reviews your request to join as a Student/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Go to sign in" })).toHaveAttribute("href", "/login");
    // ADR-045 §7: a lost email has a resend, not a second registration (IR-643).
    expect(screen.getByRole("link", { name: "resend verification email" }))
      .toHaveAttribute("href", "/verify-email/resend");

    // The folder is closed (IR-709): every tab is a plain label, never a link or a button.
    const nav = steps();
    expect(within(nav).queryAllByRole("link")).toEqual([]);
    expect(within(nav).queryAllByRole("button")).toEqual([]);
    expect(within(nav).getAllByRole("listitem")).toHaveLength(3);
    expect(nav).toHaveTextContent(/Identity, completed.*Affiliation, completed.*Security & agreement, completed/);

    // The form is gone: the confirmation replaces it rather than sitting under it.
    expect(screen.queryByRole("textbox", { name: "First name" })).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("says what happens next, how sign in works meanwhile, and what to do about a wrong address (IR-709)", async () => {
    const user = userEvent.setup();
    acceptRegistration();
    const { container } = renderSignup();
    await submit(user);
    await screen.findByRole("heading", { level: 2, name: "Check your email" });

    const next = screen.getByRole("list", { name: "What happens next" });
    const [verify, review] = within(next).getAllByRole("listitem");
    expect(verify).toHaveTextContent("Open the link in that email to verify your address.");
    expect(review).toHaveTextContent(
      "An administrator reviews your request to join as a Student, and emails you when they decide.",
    );

    expect(screen.getByText(
      "You can sign in once it is verified. Signing in shows that your request is waiting.",
    )).toBeInTheDocument();
    // IR-804: the earlier request no longer waits for a decline. An account
    // nobody verifies is deleted after 30 days (ADR-051 decision 24, IR-705).
    expect(screen.getByText(
      "If that address is wrong, register again with the right one. "
      + "An account that is never verified is deleted after 30 days.",
    )).toBeInTheDocument();
    expect(screen.queryByText(/stays pending until/)).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Go to sign in" })).toHaveAttribute("href", "/login");
    await expectNoBlockingA11yViolations(container);
  });

  it("shows the server's retry guidance when registering again too soon (IR-804)", async () => {
    const user = userEvent.setup();
    const register = vi.spyOn(authApi, "register").mockRejectedValueOnce({
      response: {
        status: 429,
        data: { code: "rate_limited", detail: "Too many requests. Try again later.", retry_after: 42 },
      },
    });
    const { container } = renderSignup();
    await submit(user);

    await waitFor(() => expect(register).toHaveBeenCalledTimes(1));
    const alert = await screen.findByRole("alertdialog", { name: "Registration failed" });
    expect(alert).toHaveTextContent("Too many requests — try again in about 42 seconds.");
    // The form stays, with what was typed, so Register can be pressed again.
    expect(screen.getByRole("button", { name: "Register" })).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("reads the wait from the throttle's words when the body names none (IR-804)", async () => {
    const user = userEvent.setup();
    vi.spyOn(authApi, "register").mockRejectedValueOnce({
      response: { status: 429, data: { detail: "Request was throttled. Expected available in 9 seconds." } },
    });
    renderSignup();
    await submit(user);

    expect(await screen.findByRole("alertdialog")).toHaveTextContent("Too many requests — try again in about 9 seconds.");
  });

  it("shows no password anywhere on the confirmation (IR-709)", async () => {
    const user = userEvent.setup();
    acceptRegistration();
    const { container } = renderSignup();
    await submit(user);
    await screen.findByRole("heading", { level: 2, name: "Check your email" });

    expect(container).not.toHaveTextContent("IrisDemo123!");
    expect(screen.queryByLabelText(/password/i)).not.toBeInTheDocument();
    for (const role of ["textbox", "checkbox", "combobox", "radio"] as const) {
      expect(screen.queryAllByRole(role)).toEqual([]);
    }
  });
});

/**
 * A refused registration says why, where it applies (IR-540), and takes the
 * registrant to the earliest step a field refusal names (IR-708). A failure
 * with nothing to say about the fields stays on Security, every answer kept.
 */
describe("a refused registration", { timeout: 30_000 }, () => {
  const refuse = (data: unknown, status = 400) =>
    vi.spyOn(authApi, "register").mockRejectedValue({ response: { status, data } });

  it("says how long to wait when the rate limit answers, keeping the form (IR-661)", async () => {
    const user = userEvent.setup();
    refuse({ detail: "Request was throttled. Expected available in 1800 seconds." }, 429);
    renderSignup();
    await submit(user);

    const alert = await screen.findByRole("alertdialog");
    expect(alert).toHaveTextContent("about 30 minutes");
    expect(alert).not.toHaveTextContent("throttled");
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
  });

  it("shows every reason the server refused a password, not just the first (IR-647)", async () => {
    const user = userEvent.setup();
    refuse({ password: ["This password is too common.", "This password is entirely numeric."] });
    const { container } = renderSignup();
    await submit(user);

    await waitFor(() =>
      expect(screen.getByLabelText("Password")).toHaveAccessibleDescription(
        "This password is too common. This password is entirely numeric.",
      ),
    );
    await expectNoBlockingA11yViolations(container);
  });

  it("shows the server's institutional-domain refusal on the email field, word for word (IR-660)", async () => {
    // The server's setting is the one source for the accepted domains: the
    // screen names none of its own and shows what the refusal says.
    const user = userEvent.setup();
    const message = "Register with your institutional email address, ending in @cit.edu.";
    refuse({ email: [message] });
    renderSignup();
    await submit(user);

    await waitFor(() => expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity"));
    await closeDialog(user);
    await waitFor(() => expect(email()).toHaveFocus());
    expect(email()).toHaveAccessibleDescription(message);
    expect(email()).toHaveAttribute("aria-invalid", "true");
  });

  it("takes a duplicate email back to Identity, on the email field, keeping everything else", async () => {
    const user = userEvent.setup();
    refuse({ email: ["This email address is already registered."] });
    const { container } = renderSignup();
    await submit(user);

    await waitFor(() => expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity"));
    const dialog = screen.getByRole("alertdialog", { name: "We brought you back to Identity" });
    expect(dialog).toHaveAccessibleDescription(/everything else you entered is kept/i);
    // Nothing was added inside the form, so the step did not move (IR-1303).
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    await closeDialog(user);
    // Closing it starts them on the field that was refused.
    await waitFor(() => expect(email()).toHaveFocus());
    expect(email()).toHaveAccessibleDescription("This email address is already registered.");
    expect(email()).toHaveAttribute("aria-invalid", "true");
    expect(email()).toHaveValue("juan@cit.edu");
    expect(firstName()).toHaveValue(" Juan ");

    // Leaving the field without changing it keeps the server's message.
    await user.click(email());
    await user.tab();
    expect(email()).toHaveAccessibleDescription("This email address is already registered.");

    // Affiliation and Security stay completed; Identity is not, until the email changes.
    expect(tab(/^Affiliation, completed$/)).toBeInTheDocument();
    expect(tab(/^Security & agreement, completed$/)).toBeInTheDocument();
    await user.click(tab(/^Affiliation, completed$/));
    expect(within(steps()).getByRole("link", { name: "Identity, not started" })).toHaveAttribute("aria-disabled", "true");
    expect(college()).toHaveDisplayValue("College of Computer Studies");
    await user.click(screen.getByRole("button", { name: "Back" }));
    await user.clear(email());
    await user.type(email(), "juan.dc@cit.edu");
    expect(email()).not.toHaveAttribute("aria-invalid");

    await user.click(tab(/^Security & agreement, completed$/));
    expect(tab(/^Identity, completed$/)).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toHaveValue("IrisDemo123!");
    expect(screen.getByRole("checkbox", { name: CONSENT })).toBeChecked();
    await expectNoBlockingA11yViolations(container);
  });

  it("keeps Identity closed to Continue while the refused email is unchanged", async () => {
    const user = userEvent.setup();
    refuse({ email: ["This email address is already registered."] });
    renderSignup();
    await submit(user);
    await waitFor(() => expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity"));
    await closeDialog(user);

    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
    expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity");
    expect(email()).toHaveAccessibleDescription("This email address is already registered.");
  });

  it("takes a role refusal back to Identity, said on the role group until the role changes", async () => {
    const user = userEvent.setup();
    refuse({ role_name: ["This role is not open for registration."] });
    const { container } = renderSignup();
    await submit(user);

    await waitFor(() => expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity"));
    expect(screen.getByRole("alertdialog", { name: "We brought you back to Identity" })).toBeInTheDocument();
    await closeDialog(user);
    // The role has no invalid state of its own, so focus goes to the chosen one.
    await waitFor(() => expect(screen.getByRole("radio", { name: "Student" })).toHaveFocus());
    const roles = screen.getByRole("radiogroup", { name: "I am registering as" });
    expect(roles).toHaveAccessibleDescription("This role is not open for registration.");
    await expectNoBlockingA11yViolations(container);

    await user.click(screen.getByRole("radio", { name: "Adviser" }));
    expect(roles).not.toHaveAccessibleDescription(/not open/);
  });

  it("takes an affiliation refusal back to Affiliation, on its field", async () => {
    const user = userEvent.setup();
    refuse({ course_id: ["This program is not open for registration."] });
    const { container } = renderSignup();
    await submit(user);

    await waitFor(() => expect(stepHeading()).toHaveTextContent("Step 2 of 3 · Affiliation"));
    expect(screen.getByRole("alertdialog", { name: "We brought you back to Affiliation" })).toBeInTheDocument();
    await closeDialog(user);
    await waitFor(() => expect(program()).toHaveFocus());
    expect(program()).toHaveAccessibleDescription("This program is not open for registration.");
    expect(program()).toHaveDisplayValue("BS Computer Science");
    await expectNoBlockingA11yViolations(container);
  });

  it("keeps a password-policy refusal on Security, on the password field, with no return alert", async () => {
    const user = userEvent.setup();
    refuse({ password: ["This password is too common."] });
    const { container } = renderSignup();
    await submit(user);

    await waitFor(() => expect(screen.getByLabelText("Password")).toHaveAccessibleDescription("This password is too common."));
    expect(stepHeading()).toHaveTextContent("Step 3 of 3 · Security & agreement");
    expect(screen.queryByText(/We brought you back/)).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("goes to the earliest step with an error when several have one", async () => {
    const user = userEvent.setup();
    refuse({
      password: ["This password is too common."],
      department_id: ["Choose a department in this college."],
      first_name: ["Enter your name as CIT-U records it."],
    });
    renderSignup();
    await submit(user, "Adviser");

    await waitFor(() => expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity"));
    expect(firstName()).toHaveAccessibleDescription("Enter your name as CIT-U records it.");
    await closeDialog(user);
    await waitFor(() => expect(firstName()).toHaveFocus());
    await user.clear(firstName());
    await user.type(firstName(), "Juana");
    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
    expect(stepHeading()).toHaveTextContent("Step 2 of 3 · Affiliation");
    expect(department()).toHaveAccessibleDescription("Choose a department in this college.");
  });

  it("puts errors named the server's way on the field they mean", async () => {
    const user = userEvent.setup();
    refuse({ confirm_password: ["Passwords do not match."] });
    renderSignup();
    await submit(user);

    await waitFor(() =>
      expect(screen.getByLabelText("Confirm password")).toHaveAccessibleDescription("Passwords do not match."),
    );
  });

  it("shows an error that belongs to no field in a dialog, then returns to Register (IR-1303)", async () => {
    const user = userEvent.setup();
    refuse({ non_field_errors: ["Registration is closed for now."] });
    renderSignup();
    await submit(user);

    const dialog = await screen.findByRole("alertdialog", { name: "Registration failed" });
    expect(dialog).toHaveAccessibleDescription("Registration is closed for now.");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    await closeDialog(user);
    await waitFor(() => expect(screen.getByRole("button", { name: "Register" })).toHaveFocus());
  });

  it("says IRIS could not be reached when no reply came, and blames no field", async () => {
    const user = userEvent.setup();
    vi.spyOn(authApi, "register").mockRejectedValue(new Error("Network Error"));
    renderSignup();
    await submit(user);

    const alert = await screen.findByRole("alertdialog", { name: "IRIS can't be reached right now" });
    expect(alert).toHaveTextContent(/not a problem with what you typed/);
    expect(screen.getByLabelText("Password")).not.toHaveAttribute("aria-invalid");
    expect(stepHeading()).toHaveTextContent("Step 3 of 3 · Security & agreement");
    expect(screen.getByLabelText("Password")).toHaveValue("IrisDemo123!");
  });

  it("stays on Security with every answer kept when the server fails", async () => {
    const user = userEvent.setup();
    refuse({ email: ["ignored on a 5xx"] }, 503);
    const { container } = renderSignup();
    await submit(user);

    const alert = await screen.findByRole("alertdialog", { name: "IRIS can't be reached right now" });
    expect(alert).toHaveTextContent(/not a problem with what you typed/);
    expect(stepHeading()).toHaveTextContent("Step 3 of 3 · Security & agreement");
    expect(screen.getByLabelText("Password")).toHaveValue("IrisDemo123!");
    expect(screen.getByLabelText("Confirm password")).toHaveValue("IrisDemo123!");
    expect(screen.getByRole("checkbox", { name: CONSENT })).toBeChecked();
    expect(tab(/^Identity, completed$/)).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("leaves no password in localStorage or sessionStorage after a refused and then a successful submit", async () => {
    const user = userEvent.setup();
    vi.spyOn(authApi, "register")
      .mockRejectedValueOnce({ response: { status: 400, data: { email: ["This email address is already registered."] } } })
      .mockResolvedValue({ data: {} } as never);
    renderSignup();
    await submit(user);

    await waitFor(() => expect(stepHeading()).toHaveTextContent("Step 1 of 3 · Identity"));
    await user.clear(email());
    await user.type(email(), "juan.dc@cit.edu");
    await user.click(tab(/^Security & agreement, completed$/));
    await user.click(screen.getByRole("button", { name: "Register" }));
    await screen.findByRole("heading", { name: "Check your email" });

    for (const store of [localStorage, sessionStorage]) {
      for (let i = 0; i < store.length; i++) {
        expect(store.getItem(store.key(i)!)).not.toContain("IrisDemo123!");
      }
    }
  });
});

/**
 * The college, program and department lists failing to load (IR-540). Before,
 * a toast said "Please refresh." and left three empty selects behind it.
 */
describe("form options that fail to load", { timeout: 30_000 }, () => {
  it("offers retry when a reference response has the wrong shape", async () => {
    const user = userEvent.setup();
    vi.spyOn(accountsApi, "colleges")
      .mockResolvedValueOnce({ data: { results: [null] } } as never)
      .mockResolvedValue(page(COLLEGES) as never);
    vi.spyOn(accountsApi, "departments").mockResolvedValue(page(DEPARTMENTS) as never);
    vi.spyOn(accountsApi, "courses").mockResolvedValue(page(COURSES) as never);
    stubNotice();
    vi.spyOn(authApi, "registrationPolicy").mockResolvedValue({ data: { email_domains: ["cit.edu"] } } as never);
    renderScreen(<SignupPage />, { route: "/signup" });
    await fillIdentity(user);

    const alert = await screen.findByRole("alert");
    await user.click(within(alert).getByRole("button", { name: "Try again" }));

    await waitFor(() =>
      expect(within(college()).getByRole("option", { name: "College of Computer Studies" })).toBeInTheDocument(),
    );
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("say so on Affiliation, and Try again fills the selects", async () => {
    const user = userEvent.setup();
    vi.spyOn(accountsApi, "colleges")
      .mockRejectedValueOnce(new Error("Network Error"))
      .mockResolvedValue(page(COLLEGES) as never);
    vi.spyOn(accountsApi, "departments").mockResolvedValue(page(DEPARTMENTS) as never);
    vi.spyOn(accountsApi, "courses").mockResolvedValue(page(COURSES) as never);
    stubNotice();
    vi.spyOn(authApi, "registrationPolicy").mockResolvedValue({ data: { email_domains: ["cit.edu"] } } as never);
    renderScreen(<SignupPage />, { route: "/signup" });
    await fillIdentity(user);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/couldn't load the colleges, programs and departments/i);

    await user.click(within(alert).getByRole("button", { name: "Try again" }));

    await waitFor(() =>
      expect(within(college()).getByRole("option", { name: "College of Computer Studies" })).toBeInTheDocument(),
    );
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    await user.click(tab(/^Identity, completed$/));
    expect(firstName()).toHaveValue(" Juan ");
  });
});


describe("registration names (IR-857)", () => {
  it("focuses an invalid last name after a valid first name and clears its error on correction", async () => {
    const user = userEvent.setup();
    renderSignup();
    await user.type(firstName(), "Ana");
    await user.type(lastName(), "Cruz4");
    await user.type(email(), "ana@cit.edu");
    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
    expect(lastName()).toHaveFocus();
    expect(lastName()).toHaveAccessibleDescription(/Last name must contain letters/);
    await user.clear(lastName());
    await user.type(lastName(), "Cruz");
    expect(lastName()).not.toHaveAttribute("aria-invalid");
    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
    expect(stepHeading()).toHaveTextContent("Affiliation");
  });

  it.each(["Ana3", "123", "---", "@#$", "\u0301", "Ana\u{1F642}"])("refuses %s on blur and Continue, then clears after correction", async (name) => {
    const user = userEvent.setup();
    const register = acceptRegistration();
    renderSignup();
    await user.type(firstName(), name);
    await user.tab();
    expect(firstName()).toHaveAttribute("aria-invalid", "true");
    expect(firstName()).toHaveAccessibleDescription(/First name/);
    await user.type(lastName(), "Cruz");
    await user.type(email(), "ana@cit.edu");
    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
    expect(firstName()).toHaveFocus();
    expect(stepHeading()).toHaveTextContent("Identity");
    expect(register).not.toHaveBeenCalled();
    await user.clear(firstName());
    await user.type(firstName(), "Ana");
    expect(firstName()).not.toHaveAttribute("aria-invalid");
    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
    expect(stepHeading()).toHaveTextContent("Affiliation");
  });

  it.each(["Student", "Adviser"] as const)("sends Unicode multipart names intact for %s, trimming only edges", async (role) => {
    const user = userEvent.setup();
    const register = acceptRegistration();
    renderSignup();
    if (role === "Adviser") await user.click(screen.getByRole("radio", { name: "Adviser" }));
    await user.type(firstName(), "  Jose\u0301 \u674e  Anne-Marie  ");
    await user.type(lastName(), "  D\u2019Arcy O'Neill  ");
    await user.type(email(), "newcomer@cit.edu");
    await user.click(screen.getByRole("button", { name: "Continue to affiliation" }));
    await fillAffiliation(user, role);
    await finish(user);
    await waitFor(() => expect(register).toHaveBeenCalledTimes(1));
    expect(register.mock.calls[0][0]).toMatchObject({ first_name: "Jose\u0301 \u674e  Anne-Marie", last_name: "D\u2019Arcy O'Neill" });
    expect(register.mock.calls[0][0]).not.toHaveProperty("middle_initial");
  });
});
