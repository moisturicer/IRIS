/**
 * RDCO's Setup tour (IR-1394): starts on a first visit once the record types
 * are read, says only what is on screen, and is marked seen under "setup".
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { setupApi, type SetupRecordType } from "@/api/setup";
import { useTourSession } from "@/features/onboarding/tourSession";
import { ROLES } from "@/lib/constants";
import { useAuthStore } from "@/store/auth.store";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { makeUser } from "@/test/authFixtures";
import { act, renderScreen, screen, userEvent } from "@/test/render";

import SetupPage from "./SetupPage";

vi.mock("@/api/accounts", () => ({
  accountsApi: { markTourSeen: vi.fn(), setToursOff: vi.fn() },
}));
const { accountsApi } = await import("@/api/accounts");

const THESIS: SetupRecordType = {
  id: 2, name: "Thesis / Research", description: "", default: true, retired: false,
  manuscript: { description: "", template_name: "" },
  requirements: [{ id: 11, name: "Release Form", is_required: true, description: "", position: 1, template_name: "", in_use: false }],
};

function signIn(toursOff = false) {
  useAuthStore.setState({
    user: { ...makeUser({ role_name: ROLES.RDCO }), tours_seen: [], tours_off: toursOff },
    accessToken: "t", isAuthenticated: true, authReady: true,
  });
}

beforeEach(() => {
  useTourSession.getState().reset();
  vi.spyOn(setupApi, "recordTypes").mockResolvedValue({ data: [THESIS] } as never);
  vi.mocked(accountsApi.markTourSeen).mockImplementation(async (key: string) => ({ data: { tours_seen: [key] } }) as never);
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.clearAllMocks();
  useAuthStore.setState({ user: null });
});

describe("the Setup tour", () => {
  it("walks RDCO through the sections, the record types and their requirements, and marks it seen", async () => {
    signIn();
    renderScreen(<SetupPage />, { route: "/rdco/setup" });
    const card = await screen.findByRole("dialog", { name: "Setup tour" });
    // Not before the record types are read: the tour would miss their steps.
    expect(screen.getByRole("tablist", { name: "Record types" })).toBeInTheDocument();
    await expectNoBlockingA11yViolations(document.body);
    const titles: string[] = [];
    for (;;) {
      titles.push(card.querySelector("h2")?.textContent ?? "");
      const next = screen.queryByRole("button", { name: "Next" });
      if (!next) break;
      await userEvent.click(next);
    }
    expect(titles).toEqual(["Setup's two sections", "Record types", "Requirements & Templates"]);
    expect(card).toHaveTextContent(/never stop anyone submitting/);
    expect(card).toHaveTextContent(/Settings › Help lists every tour/);
    await userEvent.click(screen.getByRole("button", { name: "Done" }));
    expect(accountsApi.markTourSeen).toHaveBeenCalledWith("setup");
  });

  it("does not start while tours are turned off", async () => {
    signIn(true);
    renderScreen(<SetupPage />, { route: "/rdco/setup" });
    await screen.findByRole("tablist", { name: "Record types" });
    await act(async () => {});
    expect(screen.queryByRole("dialog", { name: "Setup tour" })).not.toBeInTheDocument();
  });
});
