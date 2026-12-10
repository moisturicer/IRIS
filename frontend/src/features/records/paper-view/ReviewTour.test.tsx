/**
 * The Review workspace's guided tour (IR-997).
 *
 * Tested through the rendered workspace, as a reviewer meets it: the first-visit
 * offer, the steps, Next / Previous / Skip, starting again, and keyboard focus.
 * jsdom has no layout, so where a step *sits* on the page is not asserted here;
 * which steps exist, what they say and what they leave untouched is.
 */
import userEvent from "@testing-library/user-event";
import { useLocation } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { Capability } from "@/features/records/capabilities";
import { useTourSession } from "@/features/onboarding/tourSession";
import { useAuthStore } from "@/store/auth.store";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { act, renderScreen, screen, waitFor, within } from "@/test/render";
import type { User } from "@/types/auth";
import type { RecordDetail } from "@/types/records";

import { ReviewWorkspaceLayout } from "./ReviewWorkspaceLayout";

const api = vi.hoisted(() => ({
  tracker: vi.fn(() => new Promise(() => {})),
  documentRequestSlots: vi.fn(() => new Promise(() => {})),
  reviewComments: vi.fn(() => new Promise(() => {})),
  responseLetters: vi.fn(() => new Promise(() => {})),
}));
vi.mock("@/api/records", () => ({ recordsApi: api }));
vi.mock("@/api/accounts", () => ({
  accountsApi: { markTourSeen: vi.fn(), setToursOff: vi.fn() },
}));
const { accountsApi } = await import("@/api/accounts");

/** A reviewer with review work (IR-1396): the tour is offered once per account. */
function signIn({ seen = [] as string[], off = false, role = "ITSO" } = {}) {
  useAuthStore.setState({
    user: {
      id: 5, email: "reviewer@cit.edu", first_name: "Ana", middle_initial: "", last_name: "Reyes",
      role: 3, role_name: role, is_staff: false, is_superuser: false, is_verified: true,
      is_locked: false, consent_given: true, date_joined: "2026-01-01", college_name: "",
      department_name: "", course_name: "",
      review_access: { my_reviews: true, offices: ["itso"], is_coordinator: false },
      tours_seen: seen, tours_off: off,
    } as unknown as User,
  });
}

const record = (versions: number) => ({
  id: 7,
  title: "Flood-Risk Mapping",
  can_request_document: [],
  current_holders: [],
  files: [],
  keywords: [],
  abstract_file: null,
  my_seats: [{ id: 1, party: "itso", state: "in_review", assignment: 3, verdict_label: null, state_label: "Reviewing" }],
  versions: Array.from({ length: versions }, (_, i) => ({ number: i + 1 })),
  review_claim: null,
  routing: { send_to_rdco: false, send_to_rdco_blocked: null, route_as: null, targets: [] },
}) as unknown as RecordDetail;

/** Makes the workspace's container `width` px wide (the layout reads it through a ResizeObserver). */
function widthOf(width: number) {
  vi.stubGlobal("ResizeObserver", class {
    constructor(private readonly callback: ResizeObserverCallback) {}
    observe(target: Element) {
      this.callback([{ target, contentRect: { width, height: 600 },
        borderBoxSize: [{ blockSize: 600, inlineSize: width }] } as unknown as ResizeObserverEntry], this as unknown as ResizeObserver);
    }
    unobserve() {}
    disconnect() {}
  });
}

function openWorkspace({ versions = 2, reader = true, caps = ["comment_review"] as Capability[], route = "/records/7", office = undefined as string | undefined } = {}) {
  const rec = { ...record(versions), ...(office ? { office_review: { label: office } } : {}) } as RecordDetail;
  return renderScreen(
    <>
      <ReviewWorkspaceLayout record={rec} can={new Set(caps)} reader={reader ? <div>The paper</div> : null}
        timelineVersion={0} onChanged={() => {}} documents={null} />
      <Where />
    </>,
    { route },
  );
}

function Where() {
  const { pathname, search, hash } = useLocation();
  return <output aria-label="Address">{pathname}{search}{hash}</output>;
}

const tourDialog = () => screen.queryByRole("dialog", { name: "Review workspace tour" });
const progress = () => within(screen.getByRole("dialog", { name: "Review workspace tour" })).getByText(/^Step \d+ of \d+$/).textContent;
const stepTitle = () => within(screen.getByRole("dialog", { name: "Review workspace tour" })).getByRole("heading").textContent;

beforeEach(() => {
  localStorage.clear();
  useTourSession.getState().reset();
  signIn();
  vi.mocked(accountsApi.markTourSeen).mockImplementation(async (key: string) => ({ data: { tours_seen: [key] } }) as never);
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.clearAllMocks();
  useAuthStore.setState({ user: null });
});

describe("being offered the tour, once per account (IR-997, IR-1396)", () => {
  it("offers it to a reviewer who has not seen it, without starting it", () => {
    openWorkspace();
    expect(screen.getByRole("button", { name: "Start tour" })).toBeInTheDocument();
    expect(tourDialog()).toBeNull();
  });

  it("Not now uses it up on the account, and Take a tour stays", async () => {
    const user = userEvent.setup();
    const first = openWorkspace();
    await user.click(screen.getByRole("button", { name: "Not now" }));
    expect(screen.queryByRole("button", { name: "Start tour" })).toBeNull();
    expect(accountsApi.markTourSeen).toHaveBeenCalledWith("review");
    await waitFor(() => expect(useAuthStore.getState().user?.tours_seen).toContain("review"));

    first.unmount();
    openWorkspace();
    expect(screen.queryByRole("button", { name: "Start tour" })).toBeNull();
    expect(screen.getByRole("button", { name: "Take a tour" })).toBeInTheDocument();
  });

  it("is not offered once the account has seen it, though this browser never kept anything", () => {
    signIn({ seen: ["review"] });
    openWorkspace();
    expect(screen.queryByRole("button", { name: "Start tour" })).toBeNull();
    expect(screen.getByRole("button", { name: "Take a tour" })).toBeInTheDocument();
  });

  it("is not offered while Don't show tours again is set, and Take a tour still opens it", async () => {
    signIn({ off: true });
    const user = userEvent.setup();
    openWorkspace();
    expect(screen.queryByRole("button", { name: "Start tour" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    expect(tourDialog()).toBeInTheDocument();
  });

  it("taken from the offer and skipped, it is marked seen on the account", async () => {
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    await user.click(screen.getByRole("button", { name: "Skip tour" }));
    expect(accountsApi.markTourSeen).toHaveBeenCalledWith("review");
    expect(screen.queryByRole("button", { name: "Start tour" })).toBeNull();
  });

  it("starts from Help's ?tour=review, seen or not, and ending it goes back to the list", async () => {
    signIn({ seen: ["review"] });
    const user = userEvent.setup();
    openWorkspace({ route: "/records/7?section=review&review=open&tour=review" });
    expect(await screen.findByRole("dialog", { name: "Review workspace tour" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Skip tour" }));
    await waitFor(() => expect(screen.getByRole("status", { name: "Address" })).toHaveTextContent("/settings?tab=help#guided-tours"));
  });

  it("is never offered to someone without review work", async () => {
    useAuthStore.setState({ user: { ...useAuthStore.getState().user!, review_access: { my_reviews: false, offices: [], is_coordinator: false } } as User });
    openWorkspace();
    await act(async () => {});
    expect(screen.queryByRole("button", { name: "Start tour" })).toBeNull();
  });
});

/** Every step's title, from the one shown to the last, leaving the tour on its last step. */
async function walk(user: ReturnType<typeof userEvent.setup>) {
  const titles = [stepTitle()];
  while (screen.queryByRole("button", { name: "Next" })) {
    await user.click(screen.getByRole("button", { name: "Next" }));
    titles.push(stepTitle());
  }
  return titles;
}

/** Shows the step titled `title`, by pressing Next. */
async function stepNamed(user: ReturnType<typeof userEvent.setup>, title: string) {
  while (stepTitle() !== title) await user.click(screen.getByRole("button", { name: "Next" }));
  return within(screen.getByRole("dialog", { name: "Review workspace tour" }));
}

const REVIEWER_WALK = [
  "The paper", "Where the review stands", "The pane's tabs",
  "Documents", "Conversation", "Threads", "Changes", "Details",
  "Your part", "How a review goes",
];

describe("walking through the tour (IR-997)", () => {
  it("shows one step at a time, with progress, Next and Previous", async () => {
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));

    expect(progress()).toBe(`Step 1 of ${REVIEWER_WALK.length}`);
    expect(stepTitle()).toBe("The paper");
    expect(screen.getByRole("button", { name: "Previous" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Next" }));
    expect(progress()).toBe(`Step 2 of ${REVIEWER_WALK.length}`);
    expect(stepTitle()).toBe("Where the review stands");

    await user.click(screen.getByRole("button", { name: "Previous" }));
    expect(progress()).toBe(`Step 1 of ${REVIEWER_WALK.length}`);
  });

  it("gives every tab a step of its own, in the row's order (IR-1309)", async () => {
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    expect(await walk(user)).toEqual(REVIEWER_WALK);
  });

  it("keeps a step for Changes on the first version too, since it is always a tab (IR-1139)", async () => {
    const user = userEvent.setup();
    openWorkspace({ versions: 1 });
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    expect(await walk(user)).toContain("Changes");
  });

  it("finishes on the last step with Done, and closes", async () => {
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    await walk(user);
    expect(progress()).toBe(`Step ${REVIEWER_WALK.length} of ${REVIEWER_WALK.length}`);
    expect(screen.queryByRole("button", { name: "Next" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Done" }));
    expect(tourDialog()).toBeNull();
  });

  it("leaves out the paper's step when there is no paper", async () => {
    const user = userEvent.setup();
    openWorkspace({ reader: false });
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    expect(progress()).toBe(`Step 1 of ${REVIEWER_WALK.length - 1}`);
    expect(stepTitle()).toBe("Where the review stands");
  });

  it("points a narrow workspace at the launcher, since the pane is closed", async () => {
    widthOf(700);
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    expect(progress()).toBe("Step 1 of 2");
    await user.click(screen.getByRole("button", { name: "Next" }));
    expect(stepTitle()).toBe("The review pane");
  });

  it("offers the tour on a narrow workspace too, where the pane is closed", async () => {
    widthOf(700);
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    expect(progress()).toBe("Step 1 of 2");
  });

  it("starts the walk again when opening the pane changes which steps there are", async () => {
    widthOf(700);
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    await user.click(screen.getByRole("button", { name: "Next" }));
    expect(stepTitle()).toBe("The review pane");

    // The paper sits behind the open drawer, so its step goes.
    await user.click(screen.getByRole("button", { name: "Open review pane" }));
    expect(progress()).toBe(`Step 1 of ${REVIEWER_WALK.length - 1}`);
    expect(stepTitle()).toBe("Where the review stands");
  });

  it("ends on Your part and how a review goes, with no People & details column step (IR-1094, IR-1309)", async () => {
    widthOf(1000);
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    const titles = await walk(user);
    expect(titles.slice(-2)).toEqual(["Your part", "How a review goes"]);
    expect(titles).not.toContain("People & details");
    const step = within(screen.getByRole("dialog", { name: "Review workspace tour" }));
    expect(step.getByText("1. Claim or start it")).toBeInTheDocument();
    expect(step.getByText("3. Finish review")).toBeInTheDocument();
  });

  it("gives the columns button a step only where a tab may open on the right (IR-1094, IR-1309)", async () => {
    const user = userEvent.setup();
    for (const [width, offered] of [[1000, false], [1400, true]] as const) {
      widthOf(width);
      const { unmount } = openWorkspace();
      await user.click(screen.getByRole("button", { name: "Take a tour" }));
      expect((await walk(user)).includes("Two tabs side by side")).toBe(offered);
      unmount();
    }
  });

  it("describes a tab moved to the right column there, not in the row (IR-1309)", async () => {
    localStorage.setItem("iris-review-side-tab", "threads");
    widthOf(1400);
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    const titles = await walk(user);
    expect(titles).toContain("Threads, on the right");
    expect(titles).not.toContain("Threads");
  });
});

describe("what the steps explain (IR-1309)", () => {
  it("tells a reviewer who may start a thread how to comment on a passage", async () => {
    const user = userEvent.setup();
    openWorkspace({ caps: ["comment_review", "start_thread"] });
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    const step = within(screen.getByRole("dialog", { name: "Review workspace tour" }));
    expect(step.getByText("Comment on a passage")).toBeInTheDocument();
    expect(step.getByText(/press C or the Comment button/)).toBeInTheDocument();
    expect(step.getByText("Pins")).toBeInTheDocument();
  });

  it("does not offer commenting on a passage to a reviewer who may not start a thread", async () => {
    const user = userEvent.setup();
    openWorkspace({ caps: ["comment_review"] });
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    const step = within(screen.getByRole("dialog", { name: "Review workspace tour" }));
    expect(step.queryByText("Comment on a passage")).toBeNull();
    expect(step.getByText("Pins")).toBeInTheDocument();
  });

  it("explains drafts in Threads only while new threads can wait as drafts", async () => {
    const user = userEvent.setup();
    const cases: [Capability[], boolean][] = [
      [["comment_review", "start_thread"], false],
      [["comment_review", "start_thread", "finish_review"], true],
    ];
    for (const [caps, drafting] of cases) {
      const { unmount } = openWorkspace({ caps });
      await user.click(screen.getByRole("button", { name: "Take a tour" }));
      const step = await stepNamed(user, "Threads");
      expect(step.getByText("Start a thread")).toBeInTheDocument();
      expect(step.queryByText("Drafts") !== null).toBe(drafting);
      await user.click(screen.getByRole("button", { name: "Skip tour" }));
      unmount();
    }
  });

  it("explains the pane's header, with the resize edge only where it exists", async () => {
    const user = userEvent.setup();
    for (const [width, edge] of [[1000, true], [700, false]] as const) {
      widthOf(width);
      const { unmount } = openWorkspace();
      if (width === 700) await user.click(screen.getByRole("button", { name: "Open review pane" }));
      await user.click(screen.getByRole("button", { name: "Take a tour" }));
      const step = await stepNamed(user, "Where the review stands");
      expect(step.getByText("With …")).toBeInTheDocument();
      expect(step.queryByText("Pane width") !== null).toBe(edge);
      await user.click(screen.getByRole("button", { name: "Skip tour" }));
      unmount();
    }
  });

  it("no longer promises a fixed number of steps in the offer", () => {
    openWorkspace();
    expect(screen.getByRole("group", { name: "Guided tour" })).not.toHaveTextContent(/four-step/);
  });
});

describe("leaving the tour (IR-997)", () => {
  it("skips at once, and puts focus back on Take a tour", async () => {
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    await user.click(screen.getByRole("button", { name: "Next" }));
    await user.click(screen.getByRole("button", { name: "Skip tour" }));

    expect(tourDialog()).toBeNull();
    expect(screen.getByRole("button", { name: "Take a tour" })).toHaveFocus();
  });

  it("closes on Escape", async () => {
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    await user.keyboard("{Escape}");
    expect(tourDialog()).toBeNull();
  });

  it("moves focus into the step on open, so Enter can go on", async () => {
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    expect(screen.getByRole("dialog", { name: "Review workspace tour" })).toContainElement(document.activeElement as HTMLElement);
  });

  it("leaves the reviewer on the tab they were reading", async () => {
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("tab", { name: /Threads/ }));
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    await user.click(screen.getByRole("button", { name: "Skip tour" }));

    expect(screen.getByRole("tab", { name: /Threads/ })).toHaveAttribute("aria-selected", "true");
    expect(api.reviewComments).toHaveBeenCalledTimes(1);
  });

  it("can be started again after it was skipped or completed", async () => {
    const user = userEvent.setup();
    openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    await user.click(screen.getByRole("button", { name: "Skip tour" }));
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    expect(progress()).toBe(`Step 1 of ${REVIEWER_WALK.length}`);
  });

  it("has no blocking accessibility violations while open", async () => {
    const user = userEvent.setup();
    const { container } = openWorkspace();
    await user.click(screen.getByRole("button", { name: "Start tour" }));
    await expectNoBlockingA11yViolations(container);
  });
});

describe("each role's own actions (IR-1396)", () => {
  // Changed deliberately by IR-1413 (ADR-078): the Adviser's step is now *Accept & send*.
  const ACTION_STEPS = ["Accept & send", "Clear or request changes", "Accept & publish", "Request documents", "Request review"];
  const actionSteps = (titles: string[]) => titles.filter((t) => ACTION_STEPS.includes(t));

  it("walks an Adviser to Accept & send, and nothing of an office's or RDCO's", async () => {
    const user = userEvent.setup();
    openWorkspace({ caps: ["comment_review", "finish_review", "send_to_rdco", "request_revision"] });
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    const titles = await walk(user);
    expect(actionSteps(titles)).toEqual(["Accept & send"]);
    expect(titles.indexOf("Accept & send")).toBe(titles.indexOf("Your part") + 1);
  });

  // Changed deliberately by IR-1413: the office step is "Clear or request changes" (ADR-078 §6).
  it("tells an office reviewer how to clear for their office, and where to request documents", async () => {
    const user = userEvent.setup();
    openWorkspace({ caps: ["comment_review", "finish_review", "office_review", "request_document"], office: "ITSO" });
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    const titles = await walk(user);
    expect(actionSteps(titles)).toEqual(["Request documents", "Clear or request changes"]);
    expect(titles.indexOf("Request documents")).toBe(titles.indexOf("Documents") + 1);
  });

  it("names the office's own Clear in its step", async () => {
    const user = userEvent.setup();
    openWorkspace({ caps: ["comment_review", "finish_review", "office_review"], office: "ITSO" });
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    const card = await stepNamed(user, "Clear or request changes");
    expect(card.getByText(/Clear for ITSO/)).toBeInTheDocument();
  });

  it("walks RDCO to Request review after Details, and to Accept & publish at the end", async () => {
    const user = userEvent.setup();
    openWorkspace({ caps: ["comment_review", "finish_review", "route", "accept_publish", "keep_unlisted"] });
    await user.click(screen.getByRole("button", { name: "Take a tour" }));
    const titles = await walk(user);
    expect(actionSteps(titles)).toEqual(["Request review", "Accept & publish"]);
    expect(titles.indexOf("Request review")).toBe(titles.indexOf("Details") + 1);
  });
});
