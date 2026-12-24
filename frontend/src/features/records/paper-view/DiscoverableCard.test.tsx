/** Who can find a Proposal, on its own page (ADR-032 §8, IR-1459). */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { recordsApi } from "@/api/records";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent } from "@/test/render";
import type { RecordDetail } from "@/types/records";

import { CONSENT_TEXT } from "../consentFixture";
import { DiscoverableCard } from "./DiscoverableCard";

vi.mock("@/api/records", () => ({ recordsApi: { setVisibility: vi.fn() } }));

const mine = {
  id: 9, capabilities: ["set_visibility"], proposal_visibility: "private", visibility_consent: CONSENT_TEXT,
} as unknown as RecordDetail;
const show = (over: Partial<RecordDetail> = {}) => {
  const onChanged = vi.fn();
  return { onChanged, ...renderScreen(<DiscoverableCard record={{ ...mine, ...over }} onChanged={onChanged} />) };
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(recordsApi.setVisibility).mockResolvedValue({ data: {} } as never);
});

describe("the Discoverable card", () => {
  it("says a private Proposal is private, and what sharing it would mean", async () => {
    const { container, onChanged } = show();
    expect(screen.getByRole("status")).toHaveTextContent("Private: other IRIS users can't find it");
    const button = screen.getByRole("button", { name: "Make Discoverable" });
    expect(button).toHaveAccessibleDescription(CONSENT_TEXT);
    await userEvent.click(button);
    expect(recordsApi.setVisibility).toHaveBeenCalledWith(9, "discoverable");
    expect(onChanged).toHaveBeenCalled();
    await expectNoBlockingA11yViolations(container);
  });

  it("lets the owner stop at any time", async () => {
    show({ proposal_visibility: "discoverable" });
    await userEvent.click(screen.getByRole("button", { name: "Make private" }));
    expect(recordsApi.setVisibility).toHaveBeenCalledWith(9, "private");
  });

  it("says so when it wasn't changed", async () => {
    vi.mocked(recordsApi.setVisibility).mockRejectedValue({ response: { status: 500, data: {} } });
    const { onChanged } = show();
    await userEvent.click(screen.getByRole("button", { name: "Make Discoverable" }));
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(onChanged).not.toHaveBeenCalled();
  });

  it.each([
    ["the server doesn't offer it", { capabilities: [] }],
    ["its text didn't arrive", { visibility_consent: null }],
  ])("isn't drawn when %s", (_, over) => {
    show(over);
    expect(screen.queryByRole("region")).not.toBeInTheDocument();
  });
});
