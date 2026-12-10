/**
 * Help (IR-745): a reader sees help only for screens they can open, plus the
 * review overview and "Still stuck?", which everyone sees.
 *
 * Queries go through the accessible tree, by role and accessible name.
 */
import { afterEach, describe, expect, it } from "vitest";

import { ROLES } from "@/lib/constants";
import { useAuthStore } from "@/store/auth.store";
import { makeUser } from "@/test/authFixtures";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, within } from "@/test/render";
import type { User } from "@/types/auth";

import { HelpGuide } from "./HelpGuide";

function renderAs(overrides: Partial<User>) {
  useAuthStore.setState({ user: makeUser(overrides), isAuthenticated: true });
  return renderScreen(<HelpGuide />, { route: "/settings?tab=help" });
}

const section = (name: string) => screen.queryByRole("region", { name });

afterEach(() => useAuthStore.setState({ user: null, isAuthenticated: false }));

describe("Help", () => {
  it("lists its sections as contents that link to each one", async () => {
    const { container } = renderAs({ role_name: ROLES.STUDENT, can_author: true });

    // No title of its own since IR-1245: it is a section of Settings, whose title it sits under.
    const contents = screen.getByRole("navigation", { name: "Help contents" });
    expect(within(contents).getByRole("link", { name: "Asking IRIS" })).toHaveAttribute("href", "#ask-iris");
    expect(section("Asking IRIS")).toHaveAttribute("id", "ask-iris");
    await expectNoBlockingA11yViolations(container);
  });

  it("calls the in-paper assistant Ask IRIS, the name the screen uses (IR-1090)", () => {
    renderAs({ role_name: ROLES.STUDENT, can_author: true });

    const finding = section("Finding research")!;
    expect(within(finding).getByText(/use Ask IRIS to ask questions about that one paper/)).toBeInTheDocument();
    expect(screen.queryByText(/Paper Chat/)).not.toBeInTheDocument();
  });

  it("shows a Student how to publish, and nothing about reviewing or administration", () => {
    renderAs({ role_name: ROLES.STUDENT, can_author: true });

    expect(section("Publishing your research")).toBeInTheDocument();
    expect(section("Reviewing records")).not.toBeInTheDocument();
    expect(section("Coordinating your office")).not.toBeInTheDocument();
    expect(section("Workflow analytics")).not.toBeInTheDocument();
    expect(section("Administration")).not.toBeInTheDocument();
  });

  it("tells an author every paper starts embargoed, and who ends it (ADR-052, IR-882)", () => {
    renderAs({ role_name: ROLES.STUDENT, can_author: true });

    const publishing = section("Publishing your research")!;
    expect(within(publishing).queryByText(/asks first whether/)).not.toBeInTheDocument();
    expect(within(publishing).getByText(/Every paper starts under an embargo/)).toBeInTheDocument();
    expect(within(publishing).getByText(/outside AI companies/)).toBeInTheDocument();
    expect(within(publishing).getByText(/doesn.t end the embargo/)).toBeInTheDocument();
    expect(within(publishing).getByText(/Only your Adviser or RDCO can release it/)).toBeInTheDocument();
    // IR-974: what each record type needs, and its Templates.
    expect(within(publishing).getByRole("link", { name: "Guidelines" })).toHaveAttribute("href", "/guidelines");
  });

  it("always explains the review workflow and who to contact", () => {
    renderAs({ role_name: ROLES.STUDENT, can_author: true });

    expect(section("How a record moves through review")).toBeInTheDocument();
    const stuck = section("Still stuck?")!;
    expect(within(stuck).getByText(/Research and Development Coordinating Office/)).toBeInTheDocument();
    // The product holds no contact route for RDCO, so Help invents none.
    expect(within(stuck).queryByRole("link")).not.toBeInTheDocument();
  });

  // Changed deliberately by IR-1413 (ADR-078): the Adviser sends to the offices
  // or straight to RDCO, and RDCO reviews last.
  it("says the Adviser sends to the offices or RDCO, RDCO reviews last and only RDCO publishes", () => {
    renderAs({ role_name: ROLES.STUDENT, can_author: true });

    const workflow = section("How a record moves through review")!;
    expect(within(workflow).getByText(/to the offices that need to review it, or straight to RDCO/)).toBeInTheDocument();
    expect(within(workflow).getByText(/RDCO reviews last/)).toBeInTheDocument();
    expect(within(workflow).getByText(/Only RDCO can publish a paper/)).toBeInTheDocument();
    expect(within(workflow).queryByText(/accept and publish/)).not.toBeInTheDocument();
    expect(within(workflow).queryByText(/When the last one finishes/)).not.toBeInTheDocument();
    // IR-1355 changed this deliberately: ITSO reviews IP and patents.
    // Changed again by IR-1413: the sentence no longer says RDCO asks ITSO.
    expect(within(workflow).getByText(/ITSO reviews intellectual property and patents/)).toBeInTheDocument();
  });

  it("shows reviewing only to someone the server says has review work", () => {
    renderAs({ role_name: ROLES.ADVISER, review_access: { my_reviews: false, offices: [], is_coordinator: false } });
    expect(section("Reviewing records")).not.toBeInTheDocument();
  });

  it("shows an office member reviewing, but not analytics, coordination or publishing", () => {
    renderAs({ role_name: ROLES.ITSO, review_access: { my_reviews: true, offices: ["itso"], is_coordinator: false } });

    expect(section("Reviewing records")).toBeInTheDocument();
    // Workflow analytics is RDCO's alone since IR-1216.
    expect(section("Workflow analytics")).not.toBeInTheDocument();
    expect(section("Coordinating your office")).not.toBeInTheDocument();
    expect(section("Publishing your research")).not.toBeInTheDocument();
  });

  it("shows publishing help by the server's can_author, not the role (IR-1096)", () => {
    renderAs({ role_name: ROLES.STUDENT, can_author: false });
    expect(section("Publishing your research")).not.toBeInTheDocument();
  });

  it("shows a coordinator how to coordinate, and RDCO its administration", () => {
    renderAs({ role_name: ROLES.RDCO, review_access: { my_reviews: true, offices: ["rdco"], is_coordinator: true } });

    expect(section("Coordinating your office")).toBeInTheDocument();
    expect(section("RDCO")).toBeInTheDocument();
    expect(section("Workflow analytics")).toHaveTextContent("RDCO section of the sidebar");
  });

  it("shows the System Admin its own administration (IR-783)", () => {
    renderAs({ role_name: ROLES.SYSTEM_ADMIN, review_access: { my_reviews: false, offices: [], is_coordinator: false } });

    expect(section("Administration")).toBeInTheDocument();
    expect(section("RDCO")).not.toBeInTheDocument();
    expect(section("Coordinating your office")).not.toBeInTheDocument();
  });
});

describe("Guided tours (IR-1342, AC 5)", () => {
  it("lists every student tour, each linking to its page with ?tour=", () => {
    renderAs({ role_name: ROLES.STUDENT, can_author: true });
    const tours = section("Guided tours");
    expect(tours).toBeInTheDocument();
    const links = within(tours!).getAllByRole("link", { name: /^Take the tour/ });
    expect(links.map((l) => l.getAttribute("href"))).toEqual([
      "/?tour=discover",
      "/?publish=new&tour=publish",
      "/records/mine?tour=library",
      "/ai?tour=ask",
      "/opportunities?tour=calls",
      "/guidelines?tour=guidelines",
      "/notifications?tour=notifications",
    ]);
    expect(within(tours!).getByRole("link", { name: "Take the tour of Publish" })).toBeInTheDocument();
  });

  it("shows Don't show tours again as the account has it (IR-1349, AC 4)", () => {
    renderAs({ role_name: ROLES.STUDENT, can_author: true, tours_off: true });
    const tours = section("Guided tours")!;
    expect(within(tours).getByRole("checkbox", { name: "Don't show tours again" })).toBeChecked();
  });

  // RDCO left this list in IR-1394: every RDCO account has the Setup tour.
  it.each([
    ["an Adviser", ROLES.ADVISER],
    ["an office role", ROLES.ITSO],
  ])("is not shown to %s with no review work", (_who, role) => {
    renderAs({ role_name: role });
    expect(section("Guided tours")).not.toBeInTheDocument();
  });

  it("lists RDCO the Setup tour even with no review work (IR-1394)", () => {
    renderAs({ role_name: ROLES.RDCO });
    const tours = section("Guided tours")!;
    expect(within(tours).getByRole("link", { name: "Take the tour of Setup" })).toHaveAttribute("href", "/rdco/setup?tour=setup");
  });

  it("lists the System Admin Users, Retention and Audit Log (IR-1394)", () => {
    renderAs({ role_name: ROLES.SYSTEM_ADMIN });
    const links = within(section("Guided tours")!).getAllByRole("link", { name: /^Take the tour/ }).map((l) => l.getAttribute("href"));
    expect(links).toEqual(["/admin/users?tour=admin_users", "/admin/retention?tour=retention", "/admin/audit?tour=audit"]);
  });
});
