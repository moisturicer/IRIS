/**
 * A finished listing's candidates (IR-546): a list that separates every state
 * in words, on a reopened conversation.
 */
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { turnToMessages } from "@/lib/chatMessages";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, within } from "@/test/render";
import type { AnswerListing, ConversationTurn } from "@/types/ai";

import { ChatMessageBubble } from "./ChatMessageBubble";

const LISTING: AnswerListing = {
  completeness: "matches_found",
  wording: "Screened 5 candidate papers: 1 matched, 1 did not match, 1 uncertain, 2 could not be assessed. "
    + "These are matches found, not a complete list of the papers you can see.",
  records: [{ record_id: 1, title: "Flood Prediction" }],
  candidates: [
    { record_id: 1, title: "Flood Prediction", state: "included",
      quote: "rainfall gauge data to predict flooding", source: { field: "passage", page: 4, chunk_id: 9 } },
    { record_id: 2, title: "Tilapia Ponds", state: "excluded" },
    { record_id: 3, title: "Rainfall Note", state: "uncertain" },
    { record_id: 4, title: "Flood Hazard", state: "unassessed" },
    { record_id: 5, state: "unassessed", restricted: true },
  ],
  coverage: {
    limit: 20, selected: 5, included: 1, excluded: 1, uncertain: 1, unassessed: 2,
    more_available: false, search_degraded: false, changed: false,
  },
};

const TURN: ConversationTurn = {
  id: 3, question: "Which papers are about flooding?", resolved_question: null,
  answer: LISTING.wording, message: null, state: "generative", degraded: true, widened: false,
  partial: false, created_at: "2026-10-14", citations: [],
  listing: LISTING,
};

describe("a finished listing", () => {
  it("leads with the matches, linked to the page the quote came from", async () => {
    const { container } = renderScreen(<ChatMessageBubble message={turnToMessages(TURN)[1]} />);
    expect(screen.getByText(LISTING.wording)).toBeInTheDocument();
    const matches = screen.getByRole("list", { name: "Matching papers" });
    expect(within(matches).getByRole("link", { name: "Flood Prediction" })).toHaveAttribute("href", "/records/1?page=4");
    expect(within(matches).getByText("rainfall gauge data to predict flooding")).toBeInTheDocument();
    expect(within(matches).queryByText(/Tilapia/)).toBeNull();
    await expectNoBlockingA11yViolations(container);
  });

  it("keeps every other state, in words, behind a disclosure", async () => {
    renderScreen(<ChatMessageBubble message={turnToMessages(TURN)[1]} />);
    await userEvent.click(screen.getByText("Other candidates (4)"));
    const others = within(screen.getByRole("list", { name: "Other candidates" })).getAllByRole("listitem");
    expect(others.map((item) => item.textContent)).toEqual([
      "Tilapia Ponds · Does not match",
      "Rainfall Note · Uncertain",
      "Flood Hazard · Could not be assessed",
      "A paper IRIS may not read · Could not be assessed",
    ]);
  });

  it("states an inconclusive result without listing a match or an empty-handed apology", () => {
    const inconclusive: ConversationTurn = {
      ...TURN,
      listing: {
        ...LISTING, completeness: "inconclusive", records: [],
        wording: "Inconclusive: none of the 2 candidate papers could be assessed, so this does not show whether any match.",
        candidates: [{ record_id: 4, title: "Flood Hazard", state: "unassessed" }, { record_id: 5, title: "Tilapia", state: "unassessed" }],
      },
    };
    renderScreen(<ChatMessageBubble message={turnToMessages(inconclusive)[1]} />);
    expect(screen.getByText(/Inconclusive: none of the 2 candidate papers/)).toBeInTheDocument();
    expect(screen.queryByRole("list", { name: "Matching papers" })).toBeNull();
    expect(screen.queryByText("No papers are listed for this answer.")).toBeNull();
  });

  it("still renders an older listing that has no candidate states", () => {
    const legacy: ConversationTurn = {
      ...TURN,
      listing: { completeness: "matches_found", wording: "Matches found.", records: [{ record_id: 7, title: "Old Listing" }] },
    };
    renderScreen(<ChatMessageBubble message={turnToMessages(legacy)[1]} />);
    expect(screen.getByRole("link", { name: "Old Listing" })).toHaveAttribute("href", "/records/7");
  });
});
