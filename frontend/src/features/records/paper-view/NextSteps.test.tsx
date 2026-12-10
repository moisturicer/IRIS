/**
 * The owner's *Your next steps* (IR-1401), which replaced the Overview's
 * Revision requested box and the Action required panel (whose tests moved
 * here: who asked, their words as text, each item's status, Templates,
 * refused uploads, withdrawn requests and a failed read). Every query goes
 * through the accessible tree, by role and accessible name.
 */
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, waitFor, within } from "@/test/render";
import type { DocumentRequest, RecordDetail } from "@/types/records";

import { NextSteps } from "./NextSteps";
import { comment } from "./threads/threadFixtures";

const documentRequests = vi.fn();
const reviewComments = vi.fn();
const documentRequestTemplate = vi.fn();
vi.mock("@/api/records", () => ({
  recordsApi: {
    documentRequests: (id: number) => documentRequests(id),
    reviewComments: (id: number) => reviewComments(id),
    documentRequestTemplate: (itemId: number) => documentRequestTemplate(itemId),
  },
}));
const guidelinesList = vi.fn();
vi.mock("@/api/guidelines", () => ({
  guidelinesApi: { list: () => guidelinesList(), downloadRequirementTemplate: vi.fn() },
}));

const ADVISER_ASKED = {
  id: 3, party: "adviser", label: "Adviser", reason: "Tighten the methodology.", requested_by: "Faye Faculty",
  version: 1, created_at: "2026-12-08T02:00:00Z",
};

function record(revising: boolean, unsent = false): RecordDetail {
  return {
    id: 7, readiness: {},
    revision: {
      party: null, label: null, blocked: null, withdrawable: null, decision_blocked: null,
      open: revising ? [ADVISER_ASKED] : [],
      new_version: revising ? {
        number: 2, rereview: ["Adviser"], kept: ["ITSO"], blocked: null,
        unsent: { manuscript: unsent, details: false, uploads: [] },
      } : null,
    },
  } as unknown as RecordDetail;
}

function request(over: Partial<DocumentRequest> = {}): DocumentRequest {
  return {
    id: 1, party: "adviser", label: "Adviser", state: "open", state_label: "Open",
    message: "Add the signed endorsement.", requested_by: "Faye Faculty",
    created_at: "2026-12-08T02:00:00Z", closed_at: null, can_manage: false,
    items: [
      { id: 11, slot: null, label: "Adviser's Endorsement", state: "missing", state_label: "Missing", upload: null,
        uploaded_at: null, rejection_reason: null, decided_at: null, template_name: "endorsement.docx" },
      { id: 12, slot: null, label: "Budget sheet", state: "uploaded", state_label: "Uploaded", upload: 40,
        uploaded_at: "2026-12-09T02:00:00Z", rejection_reason: null, decided_at: null },
    ],
    ...over,
  } as DocumentRequest;
}

const openThreads = vi.fn();
const openDocuments = vi.fn();
const show = (r: RecordDetail) => renderScreen(
  <NextSteps record={r} onOpenReviewerThreads={openThreads} onOpenDocuments={openDocuments} />,
);
const stepNamed = (name: RegExp) => within(screen.getByRole("list", { name: "Steps" })).getByText(name).closest("li")!;

beforeEach(() => {
  documentRequests.mockReset().mockResolvedValue({ data: [request()] });
  reviewComments.mockReset().mockResolvedValue({ data: [
    comment({ id: 101, party: "adviser", party_label: "Adviser", answer: { kind: "addressed", note: "Done", by: "Sam", at: null } }),
    comment({ id: 102, party: "adviser", party_label: "Adviser" }),
  ] });
  documentRequestTemplate.mockReset().mockResolvedValue({ data: new Blob(["docx"]) });
  guidelinesList.mockReset().mockResolvedValue({ data: [] });
  openThreads.mockReset();
  openDocuments.mockReset();
});

describe("Your next steps", () => {
  it("after a revision, names who asked and why, and numbers three steps with the first current", async () => {
    const { container } = show(record(true));

    const card = await screen.findByRole("region", { name: "Your next steps" });
    expect(within(card).getByText("Adviser asked for changes")).toBeInTheDocument();
    expect(within(card).getByText("Tighten the methodology.")).toBeInTheDocument();
    expect(within(card).getByText("Adviser asked for documents")).toBeInTheDocument();
    expect(await within(card).findByText("2 suggestions · 1 answered")).toBeInTheDocument();
    expect(stepNamed(/Answer the comments/)).toHaveTextContent("current step");
    expect(stepNamed(/Upload what was asked/)).toHaveTextContent("to come");
    expect(stepNamed(/Submit new version/)).toHaveTextContent("Adviser reviews v2. ITSO keeps its clearance.");
    await expectNoBlockingA11yViolations(container);
  });

  it("moves on once every comment is answered, and lists each document with its status", async () => {
    reviewComments.mockResolvedValue({ data: [
      comment({ id: 101, party: "adviser", party_label: "Adviser", answer: { kind: "addressed", note: "Done", by: "Sam", at: null } }),
    ] });
    show(record(true));

    await waitFor(() => expect(stepNamed(/Answer the comments/)).toHaveTextContent("done"));
    const upload = stepNamed(/Upload what was asked/);
    expect(upload).toHaveTextContent("current step");
    expect(upload).toHaveTextContent("1 of 2 uploaded");
    const [endorsement, budget] = within(within(upload).getByRole("list", { name: "Requested documents" })).getAllByRole("listitem");
    expect(endorsement).toHaveTextContent("Requested");
    expect(budget).toHaveTextContent("Supplied");
  });

  it("opens each asker's comments and the Documents tab", async () => {
    const user = userEvent.setup();
    show(record(true));

    await user.click(await screen.findByRole("button", { name: "Read the Adviser's comments" }));
    expect(openThreads).toHaveBeenCalledWith("adviser");
    await user.click(screen.getByRole("button", { name: "Continue in Documents" }));
    expect(openDocuments).toHaveBeenCalled();
  });

  it("offers the requester's own Template", async () => {
    const user = userEvent.setup();
    show(record(true));

    await user.click(await screen.findByRole("button", { name: /Download Adviser's Adviser's Endorsement Template/ }));
    await waitFor(() => expect(documentRequestTemplate).toHaveBeenCalledWith(11));
  });

  it("for documents alone, has two steps ending in Submit added documents", async () => {
    show(record(false));

    const card = await screen.findByRole("region", { name: "Your next steps" });
    expect(within(card).getByText("Documents")).toBeInTheDocument();
    expect(stepNamed(/Upload what was asked/)).toHaveTextContent("current step");
    expect(stepNamed(/Submit added documents/)).toHaveTextContent("to come");
    expect(within(card).queryByText(/Answer the comments|Submit new version/)).toBeNull();
    expect(reviewComments).not.toHaveBeenCalled();
  });

  it("shows the reviewer's words as text, never as markup", async () => {
    documentRequests.mockResolvedValue({ data: [request({ message: "<b>bold</b> & <script>x</script>" })] });
    show(record(false));

    expect(await screen.findByText("<b>bold</b> & <script>x</script>")).toBeInTheDocument();
  });

  it("tells the owner why an upload was refused", async () => {
    documentRequests.mockResolvedValue({ data: [request({ items: [{
      ...request().items[0], rejection_reason: "The scan is unreadable.", decided_at: "2026-12-09T02:00:00Z",
    }] })] });
    show(record(false));

    expect(await screen.findByText("Adviser did not accept your last upload: “The scan is unreadable.”")).toBeInTheDocument();
  });

  it("shows nothing when nothing is asked, and drops a withdrawn request", async () => {
    documentRequests.mockResolvedValue({ data: [request({ state: "withdrawn" })] });
    show(record(false));

    await waitFor(() => expect(documentRequests).toHaveBeenCalled());
    expect(screen.queryByRole("region", { name: "Your next steps" })).not.toBeInTheDocument();
  });

  it("says so when the requests cannot be loaded, instead of showing nothing", async () => {
    documentRequests.mockRejectedValue(new Error("down"));
    show(record(false));

    expect(await screen.findByRole("alert")).toHaveTextContent("Could not load the documents reviewers asked for.");
  });
});
