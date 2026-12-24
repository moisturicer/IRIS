/** What a stranger sees of a Discoverable Proposal: five facts and no more (ADR-032 §8, IR-1459). */
import { describe, expect, it } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, within } from "@/test/render";
import type { ProposalSummary } from "@/types/records";

import { ProposalCard } from "./ProposalCard";

const LABEL = "Proposal · In development — not institutionally approved research";
const proposal: ProposalSummary = {
  id: 12, title: "River level sensors", abstract: "Low-cost sensors at eight bridges.", classification_name: "Engineering",
  authors: ["Ana Sample", "Ben Sample"], pipeline_status: "in_review", status_label: LABEL,
};

/** Fields a card must never show, should the server ever send one. */
const PRIVATE = {
  abstract_file: "SECRET-file.pdf", files: [{ name: "SECRET-file" }], versions: [{ number: 3, label: "SECRET-version" }],
  reviews: [{ comment: "SECRET-review" }], adviser_name: "SECRET-adviser", owners: [{ email: "secret@example.test" }],
  is_ip: true, embargo: { state: "active" }, needs: ["SECRET-need"],
};

describe("a proposal card", () => {
  it("shows the title, Area, authors, abstract and status, and nothing else it was sent", () => {
    renderScreen(<ProposalCard proposal={{ ...proposal, ...PRIVATE } as ProposalSummary} />);
    const card = screen.getByRole("article", { name: proposal.title });
    // The whole text of the card, so any added field fails here.
    expect(card.textContent).toBe(`Engineering${proposal.title}Ana Sample, Ben Sample${proposal.abstract}${LABEL}`);
    expect(within(card).queryByRole("link")).not.toBeInTheDocument();
    expect(within(card).getAllByRole("button")).toHaveLength(1);
  });

  it("opens the same facts with the whole abstract, by keyboard, and gives focus back", async () => {
    const { container } = renderScreen(<ProposalCard proposal={{ ...proposal, ...PRIVATE } as ProposalSummary} />);
    await userEvent.tab();
    await userEvent.keyboard("{Enter}");
    const dialog = screen.getByRole("dialog", { name: proposal.title });
    expect(within(dialog).getByRole("region").textContent).toBe(`Ana Sample, Ben Sample · Engineering${LABEL}${proposal.abstract}`);
    expect(within(dialog).queryByRole("link")).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
    await userEvent.keyboard("{Escape}");
    expect(screen.getByRole("button", { name: proposal.title })).toHaveFocus();
  });

  it("copes with a Proposal that has no Area, authors or abstract", async () => {
    renderScreen(<ProposalCard proposal={{ ...proposal, abstract: "", classification_name: null, authors: [] }} />);
    await userEvent.click(screen.getByRole("button", { name: proposal.title }));
    expect(screen.getByText("This proposal has no abstract.")).toBeInTheDocument();
  });
});
