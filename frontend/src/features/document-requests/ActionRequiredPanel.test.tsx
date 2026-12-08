/**
 * The owner's "Action required" panel on the paper view (IR-262, ADR-022 §3).
 *
 * Each open document request says who asked, why, and what is still missing.
 * Since IR-1318 nothing is uploaded here: one button opens the Documents tab. The message is the reviewer's own words and
 * is shown as text, never as markup. Every query goes through the accessible
 * tree, by role and accessible name.
 */
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { fireEvent, renderScreen, screen, waitFor, within } from "@/test/render";
import type { DocumentRequest } from "@/types/records";

import { ActionRequiredPanel } from "./ActionRequiredPanel";

const documentRequests = vi.fn();
const uploadForRequestItem = vi.fn();
const openDocuments = vi.fn();

const documentRequestTemplate = vi.fn();
vi.mock("@/api/records", () => ({
  recordsApi: {
    documentRequests: (id: number) => documentRequests(id),
    documentRequestTemplate: (itemId: number) => documentRequestTemplate(itemId),
  },
}));
vi.mock("@/api/documents", () => ({
  documentsApi: {
    uploadForRequestItem: (
      recordId: number, itemId: number, file: File, options?: { onProgress?: (p: number) => void },
    ) => uploadForRequestItem(recordId, itemId, file, options),
  },
}));

// A requested slot's Template comes from Guidelines' list (IR-973, ADR-063 decision 6).
const guidelinesList = vi.fn();
const downloadRequirementTemplate = vi.fn();
vi.mock("@/api/guidelines", () => ({
  guidelinesApi: {
    list: () => guidelinesList(),
    downloadRequirementTemplate: (id: number) => downloadRequirementTemplate(id),
  },
}));
const GUIDE = [{
  id: 2, name: "Thesis / Research", description: "",
  manuscript: { description: "", template_name: "" },
  requirements: [{ id: 3, name: "Ethics Clearance", is_required: true, description: "", template_name: "ethics-form.docx" }],
}];

const RECORD_ID = 9;

function request(overrides: Partial<DocumentRequest> = {}): DocumentRequest {
  return {
    id: 1,
    party: "ierc",
    label: "IERC",
    state: "open",
    state_label: "Open",
    message: "The signed consent forms are missing.",
    requested_by: "Ivy Ethics",
    created_at: "2026-09-20T02:00:00Z",
    closed_at: null, can_manage: false,
    items: [
      {
        id: 11, slot: 3, label: "Ethics Clearance", state: "missing",
        state_label: "Missing", upload: null, uploaded_at: null, rejection_reason: null, decided_at: null,
      },
      {
        id: 12, slot: null, label: "Consent form", state: "uploaded",
        state_label: "Uploaded", upload: 40, uploaded_at: "2026-09-21T02:00:00Z", rejection_reason: null, decided_at: null,
      },
    ],
    ...overrides,
  };
}

beforeEach(() => {
  guidelinesList.mockReset().mockResolvedValue({ data: GUIDE });
  downloadRequirementTemplate.mockReset().mockResolvedValue({ data: new Blob(["docx"]) });
  documentRequests.mockReset();
  uploadForRequestItem.mockReset().mockResolvedValue({ data: {} });
  openDocuments.mockReset();
});

describe("ActionRequiredPanel", () => {
  it("lists an open request naming who asked, their message and each item", async () => {
    documentRequests.mockResolvedValue({ data: [request()] });
    renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    const panel = await screen.findByRole("region", { name: "Action required" });
    expect(within(panel).getByRole("heading", { name: /IERC requested documents/ })).toBeInTheDocument();
    expect(within(panel).getByText("The signed consent forms are missing.")).toBeInTheDocument();

    const items = within(panel).getByRole("list", { name: /documents requested by IERC/i });
    const [missing, uploaded] = within(items).getAllByRole("listitem");
    expect(missing).toHaveTextContent("Ethics Clearance");
    // Spec §4.10's vocabulary, not the stored state's name (IR-411).
    expect(missing).toHaveTextContent("Requested");
    expect(uploaded).toHaveTextContent("Consent form");
    expect(uploaded).toHaveTextContent("Supplied");
  });

  it("offers the requested slot's Template, and none for an Other item, which has no slot", async () => {
    documentRequests.mockResolvedValue({ data: [request()] });
    renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    const items = await screen.findByRole("list", { name: /documents requested by IERC/i });
    const [missing, other] = within(items).getAllByRole("listitem");
    const template = await within(missing).findByRole("button", { name: "Download the Ethics Clearance Template, ethics-form.docx" });
    expect(template).toHaveTextContent("ethics-form.docx");
    expect(within(other).queryByRole("button", { name: /Template/ })).not.toBeInTheDocument();

    fireEvent.click(template);
    await waitFor(() => expect(downloadRequirementTemplate).toHaveBeenCalledWith(3));
  });

  it("offers the requester's own Template instead of RDCO's, and on an Other item (IR-1381)", async () => {
    documentRequestTemplate.mockResolvedValue({ data: new Blob(["form"]) });
    const [slotItem, otherItem] = request().items;
    documentRequests.mockResolvedValue({ data: [request({ items: [
      { ...slotItem, template_name: "ierc ethics form.docx" },
      { ...otherItem, template_name: "consent.pdf" },
    ] })] });
    renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    const items = await screen.findByRole("list", { name: /documents requested by IERC/i });
    const [missing, other] = within(items).getAllByRole("listitem");
    const own = within(missing).getByRole("button", { name: "Download IERC's Ethics Clearance Template, ierc ethics form.docx" });
    expect(within(missing).queryByRole("button", { name: /ethics-form\.docx/ })).not.toBeInTheDocument();
    expect(within(other).getByRole("button", { name: "Download IERC's Consent form Template, consent.pdf" })).toBeInTheDocument();

    fireEvent.click(own);
    await waitFor(() => expect(documentRequestTemplate).toHaveBeenCalledWith(11));
  });

  it("uploads nothing itself: Upload in Documents opens the review's Documents tab (IR-1318)", async () => {
    const user = userEvent.setup();
    documentRequests.mockResolvedValue({ data: [request()] });
    renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    const panel = await screen.findByRole("region", { name: "Action required" });
    expect(within(panel).queryByLabelText(/^Upload /)).not.toBeInTheDocument();
    await user.click(within(panel).getByRole("button", { name: "Upload in Documents" }));
    expect(openDocuments).toHaveBeenCalledTimes(1);
    expect(uploadForRequestItem).not.toHaveBeenCalled();
  });

  it("renders the message as text, never as markup", async () => {
    documentRequests.mockResolvedValue({
      data: [request({ message: "<b>Bold</b> <img src=x onerror=alert(1)>" })],
    });
    const { container } = renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    expect(
      await screen.findByText("<b>Bold</b> <img src=x onerror=alert(1)>"),
    ).toBeInTheDocument();
    // Structural queries on purpose, and the one exception to querying the
    // accessibility tree: what is proved here is that the message produced
    // *no* elements, and an absent <b> or <img> has no role or name to find.
    expect(container.querySelector("b")).toBeNull();
    expect(container.querySelector("img")).toBeNull();
  });

  it("shows nothing when no request is open", async () => {
    documentRequests.mockResolvedValue({
      data: [request({ state: "fulfilled", state_label: "Fulfilled" })],
    });
    renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    await waitFor(() => expect(documentRequests).toHaveBeenCalled());
    expect(screen.queryByRole("region", { name: "Action required" })).not.toBeInTheDocument();
  });

  it("shows the owner why an upload was rejected", async () => {
    documentRequests.mockResolvedValue({
      data: [request({
        items: [{
          ...request().items[0],
          rejection_reason: "The scan is unreadable; please rescan at 300 dpi.",
          decided_at: "2026-09-22T02:00:00Z",
        }],
      })],
    });
    renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    const panel = await screen.findByRole("region", { name: "Action required" });
    const [row] = within(panel).getAllByRole("listitem");
    expect(row).toHaveTextContent(
      "IERC did not accept your last upload: “The scan is unreadable; please rescan at 300 dpi.”",
    );
    expect(row).toHaveTextContent("Replacement needed");
  });

  it("drops a withdrawn request", async () => {
    documentRequests.mockResolvedValue({
      data: [request({ state: "withdrawn", state_label: "Withdrawn" })],
    });
    const { container } = renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    await waitFor(() => expect(documentRequests).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it("says so when the requests cannot be loaded, instead of showing nothing", async () => {
    documentRequests.mockRejectedValue(new Error("Network Error"));
    renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /could not load the documents reviewers asked for/i,
    );
  });

  it("has no blocking accessibility violations", async () => {
    documentRequests.mockResolvedValue({ data: [request()] });
    const { container } = renderScreen(<ActionRequiredPanel recordId={RECORD_ID} onOpenDocuments={openDocuments} />);

    await screen.findByRole("region", { name: "Action required" });
    await expectNoBlockingA11yViolations(container);
  });
});
