/**
 * The three Decisions (IR-270, ADR-047 §5): *Accept & publish* and *Keep
 * unlisted* by RDCO alone, and *Reject*, with IR-143's two carried criteria -- a stale
 * submit shows a notice, keeps the typed comment and never decides into the
 * changed record, and closing the dialog to read a document loses nothing.
 * Every query goes through the accessible tree, by role and accessible name.
 */
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { useAuthStore } from "@/store/auth.store";
import { renderScreen, screen, waitFor, within } from "@/test/render";
import type { User } from "@/types/auth";
import type { DecisionFlags, DecisionOutcome, RecordDetail } from "@/types/records";

import { DecisionDialog } from "./DecisionDialog";
import { readDecisionDraft } from "./decisionDraft";

const decide = vi.fn();

vi.mock("@/api/records", () => ({
  recordsApi: {
    decide: (id: number, body: unknown) => decide(id, body),
  },
}));

const ADVISER: DecisionFlags = {
  party: "adviser",
  outcomes: ["reject"],
  blocked: null,
  closes: { assignments: [], document_requests: 0 },
  token: "t1",
  author_hints: ["The author flagged possible intellectual property."],
};

const RDCO: DecisionFlags = {
  party: "rdco",
  outcomes: ["publish", "keep_unlisted", "reject"],
  blocked: null,
  closes: {
    assignments: [{ party: "ierc", label: "IERC", holders: ["Elena Reyes"] }],
    document_requests: 1,
  },
  token: "t1",
  author_hints: [],
};

function recordWith(decision: DecisionFlags, type = "Thesis / Research"): RecordDetail {
  return { id: 7, record_type_name: type, decision } as unknown as RecordDetail;
}

/** RDCO with nothing open: only RDCO publishes (ADR-047 §5). */
const RDCO_ALONE: DecisionFlags = { ...RDCO, closes: { assignments: [], document_requests: 0 } };

function open(outcome: DecisionOutcome, decision: DecisionFlags = RDCO_ALONE, type?: string) {
  const onClose = vi.fn();
  const onDone = vi.fn();
  const view = renderScreen(
    <DecisionDialog record={recordWith(decision, type)} outcome={outcome} onClose={onClose} onDone={onDone} />,
  );
  return { onClose, onDone, view };
}

/** The signed-in user; null is nobody signed in. */
function signInAs(id: number | null) {
  useAuthStore.setState({ user: id === null ? null : ({ id } as User) });
}

beforeEach(() => {
  sessionStorage.clear();
  signInAs(1);
  decide.mockReset().mockResolvedValue({ data: {} });
});

describe("DecisionDialog", () => {
  it("asks RDCO to publish, with no executive warning when nothing is open", async () => {
    const { onDone, view } = open("publish");

    const dialog = screen.getByRole("dialog", { name: "Publish this thesis?" });
    expect(dialog).toHaveTextContent("This publishes it to Discover");
    expect(dialog).not.toHaveTextContent("executive Decision");
    expect(screen.getByRole("textbox", { name: "Comment (optional)" })).not.toBeRequired();
    await expectNoBlockingA11yViolations(view.container);

    await userEvent.click(screen.getByRole("button", { name: "Publish" }));

    await waitFor(() => expect(onDone).toHaveBeenCalledWith("Published. It is now in Discover."));
    expect(decide).toHaveBeenCalledWith(7, { outcome: "publish", comment: "", token: "t1" });
  });

  it("names a project as a project, and the Adviser's author flags stay in the send dialog", () => {
    open("reject", ADVISER, "Project");
    const dialog = screen.getByRole("dialog", { name: "Reject and archive?" });
    expect(dialog).toHaveTextContent("This archives the project.");
    expect(dialog).not.toHaveTextContent("The author flagged");
  });

  it("tells RDCO what deciding closes", () => {
    open("publish", RDCO);

    const dialog = screen.getByRole("dialog", { name: "Publish this thesis?" });
    expect(dialog).toHaveTextContent(
      "This is RDCO's executive Decision. RDCO doesn't have to wait. IERC's open review closes",
    );
    const closes = within(dialog).getByRole("list", { name: "This also closes" });
    expect(closes).toHaveTextContent("IERC's review in progress (Elena Reyes)");
    expect(closes).toHaveTextContent("1 open document request");
    expect(within(dialog).queryByRole("list", { name: "The author flagged" })).not.toBeInTheDocument();
  });

  it("says each reviewer it takes off stops acting, and whose drafts go (IR-1226)", () => {
    open("publish", {
      ...RDCO,
      closes: {
        ...RDCO.closes!,
        assignments: [{
          party: "ierc", label: "IERC", holders: ["Elena Reyes"],
          leaving: [{
            name: "Elena Reyes",
            unresolved: { drafts: 2, open_threads: 1, document_requests: 0, revision_requests: 0 },
          }],
        }],
      },
    });

    const closes = within(screen.getByRole("dialog")).getByRole("list", { name: "This also closes" });
    expect(closes).toHaveTextContent(
      "Elena Reyes will no longer act on this review, and 2 unsent drafts of theirs will be discarded.",
    );
  });

  // IR-878 (ADR-047 §10): Unlisted is no longer terminal, so the dialog says
  // how it is published later instead of "not yet possible in IRIS".
  it("says RDCO can publish an unlisted record later, once released", async () => {
    const { onDone } = open("keep_unlisted", RDCO);

    const dialog = screen.getByRole("dialog", { name: "Accept and keep unlisted?" });
    expect(dialog).toHaveTextContent("It stays out of Discover and Ask IRIS");
    expect(dialog).toHaveTextContent("RDCO can publish it to Discover later, once its embargo is released.");
    expect(dialog).not.toHaveTextContent("not yet possible");
    await userEvent.click(screen.getByRole("button", { name: "Keep unlisted" }));

    await waitFor(() => expect(onDone).toHaveBeenCalledWith("Accepted and kept unlisted."));
  });

  it("will not reject without a reason", async () => {
    const { onDone } = open("reject");

    expect(screen.getByRole("dialog", { name: "Reject and archive?" })).toHaveTextContent(
      "The owner cannot submit a new version",
    );
    const button = screen.getByRole("button", { name: "Reject and archive" });
    expect(button).toBeDisabled();
    const box = screen.getByRole("textbox", { name: "Why is it rejected?" });
    expect(box).toBeRequired();

    await userEvent.type(box, "  It duplicates a 2023 thesis. ");
    await userEvent.click(button);

    await waitFor(() => expect(onDone).toHaveBeenCalledWith("Rejected. The record is archived."));
    expect(decide).toHaveBeenCalledWith(7, {
      outcome: "reject", comment: "It duplicates a 2023 thesis.", token: "t1",
    });
  });

  it("on a stale record shows what it would now close, keeps the text, and decides only when asked again", async () => {
    decide.mockRejectedValueOnce({
      response: {
        status: 409,
        data: {
          detail: "This record changed while you were deciding.",
          decision: { ...RDCO, token: "t2", closes: { assignments: [{ party: "ktto", label: "KTTO", holders: [] }], document_requests: 0 } },
        },
      },
    });
    const { onDone } = open("reject", RDCO);
    const box = screen.getByRole("textbox", { name: "Why is it rejected?" });
    await userEvent.type(box, "Out of scope.");

    await userEvent.click(screen.getByRole("button", { name: "Reject and archive" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("This record changed while you were deciding.");
    expect(alert).toHaveTextContent("Your reason is kept.");
    expect(box).toHaveValue("Out of scope.");
    expect(onDone).not.toHaveBeenCalled();
    const closes = screen.getByRole("list", { name: "This also closes" });
    expect(closes).toHaveTextContent("KTTO's review, not yet claimed");
    expect(closes).not.toHaveTextContent("IERC");

    // Deciding again uses the fresh token: never the one the dialog opened with.
    await userEvent.click(screen.getByRole("button", { name: "Reject and archive" }));
    await waitFor(() => expect(onDone).toHaveBeenCalled());
    expect(decide).toHaveBeenLastCalledWith(7, { outcome: "reject", comment: "Out of scope.", token: "t2" });
  });

  // IR-271: a Proposal's Adviser accepts or rejects it.
  const PROPOSAL: DecisionFlags = { ...ADVISER, outcomes: ["accept", "reject"], author_hints: [] };

  it("accepts a proposal with an optional comment, promising nothing about continuing it", async () => {
    const { onDone } = open("accept", PROPOSAL, "Proposal");

    const dialog = screen.getByRole("dialog", { name: "Accept this proposal?" });
    expect(dialog).toHaveTextContent("It leaves review and is not published to Discover");
    expect(dialog).not.toHaveTextContent(/thesis|project/i);
    expect(screen.getByRole("textbox", { name: "Comment (optional)" })).not.toBeRequired();
    await userEvent.click(screen.getByRole("button", { name: "Accept" }));

    await waitFor(() => expect(onDone).toHaveBeenCalledWith("Accepted. The proposal leaves review."));
    expect(decide).toHaveBeenCalledWith(7, { outcome: "accept", comment: "", token: "t1" });
  });

  it("rejects a proposal in the card's words, with its reason required", () => {
    open("reject", PROPOSAL, "Proposal");

    expect(screen.getByRole("dialog", { name: "Reject and archive?" })).toHaveTextContent(
      "This archives the proposal. The student will need to submit a new one.",
    );
    expect(screen.getByRole("textbox", { name: "Why is it rejected?" })).toBeRequired();
  });

  it("keeps the text when closed to read a document, per outcome, and forgets it once decided", async () => {
    const first = open("reject");
    await userEvent.type(screen.getByRole("textbox", { name: "Why is it rejected?" }), "Plagiarised section 3.");
    first.view.unmount();

    // A reject's reason never turns up as a publish comment.
    const publish = open("publish");
    expect(screen.getByRole("textbox", { name: "Comment (optional)" })).toHaveValue("");
    publish.view.unmount();

    open("reject");
    expect(screen.getByRole("textbox", { name: "Why is it rejected?" })).toHaveValue("Plagiarised section 3.");
    await userEvent.click(screen.getByRole("button", { name: "Reject and archive" }));
    await waitFor(() => expect(decide).toHaveBeenCalled());

    expect(readDecisionDraft(1, 7, "reject")).toBe("");
  });

  describe("drafts belong to the signed-in user (IR-931)", () => {
    const reason = () => screen.getByRole("textbox", { name: "Why is it rejected?" });

    it("does not show A's unsent reason to B on the same tab, and gives it back to A", async () => {
      signInAs(1);
      const first = open("reject");
      await userEvent.type(reason(), "A's unsent reason.");
      first.view.unmount();

      signInAs(2);
      const asB = open("reject");
      expect(reason()).toHaveValue("");
      asB.view.unmount();

      // Back after an idle expiry: nothing was cleared on the way out.
      signInAs(1);
      open("reject");
      expect(reason()).toHaveValue("A's unsent reason.");
    });

    it("keeps B's decision from touching A's draft", async () => {
      signInAs(1);
      const first = open("reject");
      await userEvent.type(reason(), "A's unsent reason.");
      first.view.unmount();

      signInAs(2);
      open("reject");
      expect(reason()).toHaveValue("");
      await userEvent.type(reason(), "B's reason.");
      await userEvent.click(screen.getByRole("button", { name: "Reject and archive" }));
      await waitFor(() => expect(decide).toHaveBeenCalled());

      expect(readDecisionDraft(2, 7, "reject")).toBe("");
      expect(readDecisionDraft(1, 7, "reject")).toBe("A's unsent reason.");
    });

    it("reads and writes nothing with nobody signed in, and ignores the old unkeyed key", async () => {
      sessionStorage.setItem("iris_decision_draft:7:reject", "From before the change.");
      signInAs(null);
      const none = open("reject");
      expect(reason()).toHaveValue("");

      await userEvent.type(reason(), "Nobody's draft.");
      expect(Object.keys(sessionStorage)).toEqual(["iris_decision_draft:7:reject"]);
      expect(sessionStorage.getItem("iris_decision_draft:7:reject")).toBe("From before the change.");
      none.view.unmount();

      // Signed in, the old key is not picked up either.
      signInAs(1);
      open("reject");
      expect(reason()).toHaveValue("");
    });
  });
});

it("RDCO sees the revision requests and findings its executive Decision supersedes", async () => {
  const flags: DecisionFlags = { ...RDCO, closes: { ...RDCO.closes!,
    revision_requests: [{ id: 12, party: "ierc", label: "IERC", reason: "Missing consent" }],
    findings: [{ party: "itso", label: "ITSO", comment: "Patent filing should precede publication" }],
  } };
  const { onDone } = open("publish", flags);
  expect(screen.getByText(/This is RDCO.s executive Decision/)).toHaveTextContent("Open revision requests are withdrawn.");
  expect(screen.getByText("Revision request #12 from IERC: Missing consent")).toBeInTheDocument();
  expect(screen.getByRole("region", { name: "Recorded findings" })).toHaveTextContent("Patent filing should precede publication");
  await userEvent.click(screen.getByRole("button", { name: "Publish" }));
  await waitFor(() => expect(onDone).toHaveBeenCalled());
});

// ADR-052 decision 14 as amended (IR-818, IR-882): an embargoed paper is never
// published. The server offers no Publish for it, keeping it unlisted says why,
// and a Publish dialog an embargo overtook is refused with the embargo reason.
describe("an embargo at RDCO's Decision", () => {
  const EMBARGOED: DecisionFlags = { ...RDCO_ALONE, embargo: { state: "active", until: "2099-01-01" } };
  const warning = () => screen.queryByRole("region", { name: "Under embargo" });

  it("says, when keeping it unlisted, that it can't be published until released", async () => {
    const { view } = open("keep_unlisted", EMBARGOED);

    expect(warning()).toHaveTextContent("under embargo until Jan 1, 2099, so it can't be published");
    expect(warning()).toHaveTextContent("release the embargo first");
    expect(warning()).toHaveTextContent("Kept unlisted, its text stays away from outside AI companies.");
    await expectNoBlockingA11yViolations(view.container);
  });

  it("leaves the date out rather than showing a dash when there is none", () => {
    open("keep_unlisted", { ...RDCO_ALONE, embargo: { state: "active", until: null } });

    expect(warning()).toHaveTextContent("This paper is under embargo, so it can't be published.");
  });

  it("says nothing when rejecting, where the embargo doesn't matter", () => {
    open("reject", EMBARGOED);

    expect(warning()).not.toBeInTheDocument();
  });

  it("says nothing once the embargo is released, and publishing promises Ask IRIS", () => {
    for (const embargo of [null, { state: "released", until: "2099-01-01" }] as const) {
      const { view } = open("publish", { ...RDCO_ALONE, embargo });
      expect(warning()).not.toBeInTheDocument();
      expect(screen.getByRole("dialog")).toHaveTextContent("Ask IRIS can cite it");
      view.unmount();
    }
  });

  // The server refuses the outcome before it checks the token, so an embargo set
  // while the dialog was open comes back as a 400 with the embargo reason and no
  // fresh `decision` (`decide()` in apps/reviews/decisions.py). It used to mock a
  // 409 here, which the server never sends for this case.
  it("shows the embargo reason when an embargo set meanwhile refuses the publish", async () => {
    decide.mockRejectedValueOnce({
      response: {
        status: 400,
        data: { detail: "Under embargo until 01 Jan 2099. Release the embargo, then publish." },
      },
    });
    const { onDone } = open("publish", RDCO_ALONE);
    expect(warning()).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Publish" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Under embargo until 01 Jan 2099. Release the embargo, then publish. Your comment is kept.",
    );
    expect(onDone).not.toHaveBeenCalled();
  });

  it("can't be confirmed when the record it opened on is already embargoed", () => {
    open("publish", EMBARGOED);

    expect(screen.getByRole("button", { name: "Publish" })).toBeDisabled();
  });
});

// IR-1356 (ADR-077 decision 7): RDCO is warned, never stopped, before
// publishing while an IP document is still in application.
describe("an IP document not yet filed at RDCO's Decision", () => {
  const UNFILED: DecisionFlags = { ...RDCO_ALONE, ip_in_application: ["Patent Draft", "Trademark"] };
  const warning = () => screen.queryByRole("region", { name: "IP not yet filed" });

  it("warns before publishing, naming the documents, and still lets RDCO publish", async () => {
    const { view } = open("publish", UNFILED);

    expect(warning()).toHaveTextContent("ITSO hasn't filed Patent Draft and Trademark yet.");
    expect(warning()).toHaveTextContent("cost the invention its novelty");
    expect(screen.getByRole("button", { name: "Publish" })).toBeEnabled();
    await expectNoBlockingA11yViolations(view.container);
  });

  it("says nothing when keeping it unlisted, or when everything is filed", () => {
    open("keep_unlisted", UNFILED);
    expect(warning()).toBeNull();
  });

  it("says nothing when no IP document is in application", () => {
    open("publish", { ...RDCO_ALONE, ip_in_application: [] });
    expect(warning()).toBeNull();
  });
});
