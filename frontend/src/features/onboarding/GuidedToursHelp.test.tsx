/**
 * Settings › Help's "Don't show tours again" (IR-1349, AC 4): the same account
 * setting as each tour card's tickbox, saved as soon as it changes.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ROLES } from "@/lib/constants";
import { useAuthStore } from "@/store/auth.store";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { makeUser } from "@/test/authFixtures";
import { renderScreen, screen, userEvent, waitFor } from "@/test/render";

import { GuidedToursHelp } from "./GuidedToursHelp";

vi.mock("@/api/accounts", () => ({
  accountsApi: { setToursOff: vi.fn() },
}));
const { accountsApi } = await import("@/api/accounts");
const mine = vi.fn();
vi.mock("@/api/reviews", () => ({ reviewsApi: { mine: (q: unknown) => mine(q) } }));

function signIn(toursOff: boolean) {
  useAuthStore.setState({ user: { ...makeUser({ role_name: ROLES.STUDENT }), tours_off: toursOff } });
}

const tickbox = () => screen.getByRole("checkbox", { name: "Don't show tours again" });

beforeEach(() => {
  vi.mocked(accountsApi.setToursOff).mockImplementation(async (off: boolean) => ({ data: { tours_off: off } }) as never);
});

afterEach(() => {
  vi.clearAllMocks();
  useAuthStore.setState({ user: null });
});

describe("coming back from a tour (IR-1384)", () => {
  it("focuses the link of the tour just taken, so the next is one Tab away", async () => {
    signIn(false);
    renderScreen(<GuidedToursHelp />, { route: "/settings?tab=help#guided-tours", state: { tourReturned: "library" } });
    const link = screen.getByRole("link", { name: "Take the tour of My Library" });
    await waitFor(() => expect(link).toHaveFocus());
    await userEvent.tab();
    expect(screen.getByRole("link", { name: "Take the tour of Ask IRIS" })).toHaveFocus();
  });

  it("opened any other way, takes no focus", () => {
    signIn(false);
    renderScreen(<GuidedToursHelp />, { route: "/settings?tab=help" });
    expect(document.activeElement).toBe(document.body);
  });
});

describe("the Review workspace's row (IR-1396)", () => {
  function signInReviewer() {
    useAuthStore.setState({ user: {
      ...makeUser({ role_name: ROLES.ITSO }), tours_off: false,
      review_access: { my_reviews: true, offices: ["itso"], is_coordinator: false },
    } } as never);
  }
  const row = (record: number) => ({ record, opens: "review" });

  it("opens the first paper waiting in My Reviews, with the tour", async () => {
    signInReviewer();
    mine.mockImplementation(async (q: { tab: string }) => ({ data: { rows: q.tab === "to_review" ? [row(8), row(9)] : [] } }));
    renderScreen(<GuidedToursHelp />);
    const link = await screen.findByRole("link", { name: "Take the tour of Review workspace" });
    expect(link).toHaveAttribute("href", "/records/8?section=review&review=open&tour=review");
  });

  it("falls back to a paper in review when nothing is waiting", async () => {
    signInReviewer();
    mine.mockImplementation(async (q: { tab: string }) => ({ data: { rows: q.tab === "in_review" ? [row(11)] : [] } }));
    renderScreen(<GuidedToursHelp />);
    const link = await screen.findByRole("link", { name: "Take the tour of Review workspace" });
    expect(link).toHaveAttribute("href", "/records/11?section=review&review=open&tour=review");
  });

  it("with no paper to review, says so and links to My Reviews", async () => {
    signInReviewer();
    mine.mockResolvedValue({ data: { rows: [] } });
    renderScreen(<GuidedToursHelp />);
    expect(await screen.findByText(/Open a paper you review/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "My Reviews" })).toHaveAttribute("href", "/review");
    expect(screen.queryByRole("link", { name: "Take the tour of Review workspace" })).toBeNull();
  });
});

describe("Don't show tours again in Settings › Help", () => {
  it("ticking it saves it to the account and says so", async () => {
    signIn(false);
    const { container } = renderScreen(<GuidedToursHelp />);
    expect(tickbox()).not.toBeChecked();
    await userEvent.click(tickbox());

    expect(accountsApi.setToursOff).toHaveBeenCalledWith(true);
    expect(useAuthStore.getState().user?.tours_off).toBe(true);
    expect(await screen.findByText("Saved. Tours won't start by themselves.")).toBeInTheDocument();
    expect(tickbox()).toBeChecked();
    await expectNoBlockingA11yViolations(container);
  });

  it("unticking it turns tours back on", async () => {
    signIn(true);
    renderScreen(<GuidedToursHelp />);
    expect(tickbox()).toBeChecked();
    await userEvent.click(tickbox());

    expect(accountsApi.setToursOff).toHaveBeenCalledWith(false);
    expect(await screen.findByText("Saved. Tours start again on the pages you haven't toured.")).toBeInTheDocument();
    expect(tickbox()).not.toBeChecked();
  });

  it("a failed save puts it back and says so", async () => {
    vi.mocked(accountsApi.setToursOff).mockRejectedValue(new Error("offline"));
    signIn(false);
    renderScreen(<GuidedToursHelp />);
    await userEvent.click(tickbox());

    expect(await screen.findByText("Could not save Don't show tours again. Try again.")).toBeInTheDocument();
    await waitFor(() => expect(tickbox()).not.toBeChecked());
    expect(useAuthStore.getState().user?.tours_off).toBe(false);
  });
});
