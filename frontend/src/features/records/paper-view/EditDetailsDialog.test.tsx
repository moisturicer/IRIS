/**
 * Edit details (IR-411; spec §4.6, Appendix F · F5): the record's metadata in
 * a dialog over Paper View, on the same `MetadataForm` Publish uses. It
 * replaces the Edit Record page.
 *
 * Whether it is *offered* is the capabilities adapter's decision, tested in
 * `capabilities.test.ts` and on the page in `PaperViewPage.test.tsx`. Here:
 * it opens on the record's saved values, saves them as one PATCH, and hands
 * the re-read record back so the page shows the change at once.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { makeUser } from "@/test/authFixtures";
import { pretendLaidOut } from "@/test/layout";
import { renderScreen, screen, userEvent, waitFor, within } from "@/test/render";
import { ROLES } from "@/lib/constants";
import type { RecordDetail } from "@/types/records";

import { CONSENT_TEXT } from "../consentFixture";
import { EditDetailsDialog } from "./EditDetailsDialog";

vi.mock("@/api/records", () => ({
  recordsApi: {
    classifications: vi.fn(),
    pscedList: vi.fn(),
    update: vi.fn(),
    detail: vi.fn(),
    setVisibility: vi.fn(),
  },
}));
vi.mock("@/api/accounts", () => ({ accountsApi: { listAdvisers: vi.fn() } }));

const { recordsApi } = await import("@/api/records");
const { accountsApi } = await import("@/api/accounts");

const OWNER_ID = 40;
const ADVISER_ID = 21;

function page<T>(results: T[]) {
  return { data: { count: results.length, next: null, previous: null, results } };
}

const saved = {
  id: 9,
  title: "Clearance-aware resubmission in a research office",
  abstract: "An abstract that is comfortably longer than the thirty-character minimum.",
  year_accomplished: 2026,
  adviser: ADVISER_ID,
  authors: [{ id: 1, name: "Ada Reyes", role: null }],
  classification: "Computing",
  psced: null,
  is_ip: true,
  requires_ethics_review: false,
  for_commercialization: false,
  pipeline_status: "draft",
  workflow_state: "draft",
  capabilities: ["edit_details"],
} as unknown as RecordDetail;

beforeEach(() => {
  vi.mocked(recordsApi.classifications).mockResolvedValue(page([{ id: 5, name: "Computing" }]) as never);
  vi.mocked(recordsApi.pscedList).mockResolvedValue(page([{ id: 9, name: "Information Technology" }]) as never);
  vi.mocked(accountsApi.listAdvisers).mockResolvedValue(
    page([makeUser({ id: ADVISER_ID, first_name: "Maria", last_name: "Santos", role_name: ROLES.ADVISER })]) as never,
  );
  vi.mocked(recordsApi.update).mockResolvedValue({ data: { id: 9 } } as never);
  vi.mocked(recordsApi.detail).mockResolvedValue({ data: { ...saved, title: "A sharper title for the study" } } as never);
});

afterEach(() => vi.clearAllMocks());

function renderDialog(onSaved = vi.fn(), onClose = vi.fn(), record = saved) {
  renderScreen(<EditDetailsDialog record={record} selfId={OWNER_ID} onSaved={onSaved} onClose={onClose} />);
  return { onSaved, onClose };
}

describe("Edit details", () => {
  it("opens as a dialog on the record's saved values", async () => {
    renderDialog();

    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    expect(await within(dialog).findByRole("textbox", { name: /Title/ })).toHaveValue(saved.title);
    expect(within(dialog).getByRole("textbox", { name: /Abstract/ })).toHaveValue(saved.abstract);
    expect(within(dialog).getByRole("list", { name: "Authors added" })).toHaveTextContent("Ada Reyes");
  });

  it("saves the details as one PATCH and hands back the re-read record", async () => {
    const user = userEvent.setup();
    const { onSaved } = renderDialog();
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    const title = await within(dialog).findByRole("textbox", { name: /Title/ });

    await user.clear(title);
    await user.type(title, "A sharper title for the study");
    await user.click(within(dialog).getByRole("button", { name: "Save details" }));

    await waitFor(() => expect(recordsApi.update).toHaveBeenCalledTimes(1));
    const [id, payload] = vi.mocked(recordsApi.update).mock.calls[0];
    expect(id).toBe(9);
    expect(payload).toMatchObject({
      title: "A sharper title for the study",
      adviser: ADVISER_ID,
      authors: ["Ada Reyes"],
      classification: 5,
      is_ip: true,
    });
    // Hints stay hints: no office is requested from here (ADR-032, IR-408).
    expect(payload).not.toHaveProperty("requested_itso");
    await waitFor(() =>
      expect(onSaved).toHaveBeenCalledWith(expect.objectContaining({ title: "A sharper title for the study" })),
    );
  });

  it("does not save details the schema refuses, and says which", async () => {
    const user = userEvent.setup();
    renderDialog();
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    const title = await within(dialog).findByRole("textbox", { name: /Title/ });

    await user.clear(title);
    await user.click(within(dialog).getByRole("button", { name: "Save details" }));

    expect(await within(dialog).findByText(/Title must be at least 5 characters/)).toBeInTheDocument();
    expect(recordsApi.update).not.toHaveBeenCalled();
  });

  it("keeps the dialog open with the server's reason when the save is refused", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.update).mockRejectedValueOnce({
      response: { status: 400, data: { detail: "This record can no longer be edited." } },
    });
    const { onSaved } = renderDialog();
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    await within(dialog).findByRole("textbox", { name: /Title/ });

    await user.click(within(dialog).getByRole("button", { name: "Save details" }));

    expect(await within(dialog).findByRole("alert")).toHaveTextContent("This record can no longer be edited.");
    expect(onSaved).not.toHaveBeenCalled();
  });

  it("closes on Cancel without saving", async () => {
    const user = userEvent.setup();
    const { onClose } = renderDialog();
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    await within(dialog).findByRole("textbox", { name: /Title/ });

    await user.click(within(dialog).getByRole("button", { name: "Cancel" }));

    expect(onClose).toHaveBeenCalled();
    expect(recordsApi.update).not.toHaveBeenCalled();
  });

  it("has no serious or critical accessibility violations", async () => {
    renderDialog();
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    await within(dialog).findByRole("textbox", { name: /Title/ });

    await expectNoBlockingA11yViolations(document.body);
  });
});

// IR-507 (ADR-032 §10 Amendment): once submitted, the Adviser and the hints
// are fixed. The server refuses a change to them; the form neither offers one
// nor sends them.
describe("Edit details while a revision is asked for", () => {
  const revising = {
    ...saved,
    pipeline_status: "in_review",
    workflow_state: "awaiting_resubmission",
  } as unknown as RecordDetail;

  function renderRevising() {
    renderScreen(<EditDetailsDialog record={revising} selfId={OWNER_ID} onSaved={vi.fn()} onClose={vi.fn()} />);
  }

  it("shows the Adviser and the hints but offers no way to change them", async () => {
    renderRevising();
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    await within(dialog).findByRole("textbox", { name: /Title/ });

    expect(within(dialog).getByText("Maria Santos")).toBeInTheDocument();
    expect(within(dialog).queryByRole("combobox", { name: /Adviser/, hidden: true })).not.toBeInTheDocument();
    // The hints sit inside More details, closed by default: `hidden` reads it shut.
    expect(
      within(dialog).getByRole("list", { name: "Flagged for your adviser", hidden: true }),
    ).toHaveTextContent("Possible intellectual property");
    expect(within(dialog).queryByRole("checkbox", { hidden: true })).not.toBeInTheDocument();
  });

  it("saves the details without the fixed fields", async () => {
    const user = userEvent.setup();
    renderRevising();
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    const title = await within(dialog).findByRole("textbox", { name: /Title/ });

    await user.clear(title);
    await user.type(title, "A sharper title for the study");
    await user.click(within(dialog).getByRole("button", { name: "Save details" }));

    await waitFor(() => expect(recordsApi.update).toHaveBeenCalledTimes(1));
    const [, payload] = vi.mocked(recordsApi.update).mock.calls[0];
    expect(payload).toMatchObject({ title: "A sharper title for the study", authors: ["Ada Reyes"] });
    for (const field of ["adviser", "is_ip", "requires_ethics_review", "for_commercialization"]) {
      expect(payload).not.toHaveProperty(field);
    }
  });

  it("lets an authorized editor declare origin and publication year separately", async () => {
    const user = userEvent.setup();
    renderRevising();
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    await within(dialog).findByRole("textbox", { name: /Title/ });
    await user.selectOptions(within(dialog).getByRole("combobox", { name: "Research origin" }), "imported_reference");
    await user.type(within(dialog).getByRole("spinbutton", { name: "Publication year" }), "2017");
    await user.click(within(dialog).getByRole("button", { name: "Save details" }));
    await waitFor(() => expect(recordsApi.update).toHaveBeenCalledTimes(1));
    expect(vi.mocked(recordsApi.update).mock.calls[0][1]).toMatchObject({ origin: "imported_reference", publication_year: 2017 });
  });

  it("saves a legacy record that has no Adviser recorded", async () => {
    // Found in the browser check: the hidden Adviser was still validated, so
    // Save sent nothing and said nothing.
    const user = userEvent.setup();
    const legacy = { ...revising, adviser: null } as unknown as RecordDetail;
    renderScreen(<EditDetailsDialog record={legacy} selfId={OWNER_ID} onSaved={vi.fn()} onClose={vi.fn()} />);
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    await within(dialog).findByRole("textbox", { name: /Title/ });

    expect(within(dialog).getByText("None recorded")).toBeInTheDocument();
    await user.click(within(dialog).getByRole("button", { name: "Save details" }));

    await waitFor(() => expect(recordsApi.update).toHaveBeenCalledTimes(1));
    expect(vi.mocked(recordsApi.update).mock.calls[0][1]).not.toHaveProperty("adviser");
  });

  it("Tab from a closed More details reaches Cancel, not the fields hidden inside it", async () => {
    // IR-516, found in IR-507's browser check: the trap counted the closed
    // details' selects as tabbable, aimed Tab at one, and focus went nowhere.
    const layout = pretendLaidOut();
    try {
      const user = userEvent.setup();
      renderRevising();
      const dialog = await screen.findByRole("dialog", { name: "Edit details" });
      await within(dialog).findByRole("textbox", { name: /Title/ });

      within(dialog).getByText("More details").closest("summary")!.focus();
      await user.tab();

      expect(within(dialog).getByRole("button", { name: "Cancel" })).toHaveFocus();
    } finally {
      layout.mockRestore();
    }
  });

  it("has no serious or critical accessibility violations", async () => {
    renderRevising();
    const dialog = await screen.findByRole("dialog", { name: "Edit details" });
    await within(dialog).findByRole("textbox", { name: /Title/ });

    await expectNoBlockingA11yViolations(document.body);
  });
});

/** A Proposal's owner chooses who can find it (ADR-032 §8, IR-1459). */
describe("Discoverable", () => {
  const proposal = {
    ...saved, record_type: "Proposal", record_type_name: "Proposal", pipeline_status: "in_review", workflow_state: "awaiting_resubmission",
    capabilities: ["edit_details", "set_visibility"], proposal_visibility: "private", visibility_consent: CONSENT_TEXT,
  } as unknown as RecordDetail;
  const box = () => screen.findByRole("checkbox", { name: "Make this proposal Discoverable" });
  const save = () => userEvent.click(screen.getByRole("button", { name: "Save details" }));

  it("is off by default, says exactly what is shared, and is stored with Save", async () => {
    const { onSaved } = renderDialog(undefined, undefined, proposal);
    expect(await box()).not.toBeChecked();
    expect(await box()).toHaveAccessibleDescription(CONSENT_TEXT);
    await userEvent.click(await box());
    expect(recordsApi.setVisibility).not.toHaveBeenCalled();
    await save();
    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(recordsApi.setVisibility).toHaveBeenCalledWith(9, "discoverable");
    expect(vi.mocked(recordsApi.update).mock.calls[0][1]).not.toHaveProperty("proposal_visibility");
  });

  it("sends nothing about it when it wasn't changed", async () => {
    const { onSaved } = renderDialog(undefined, undefined, proposal);
    await box();
    await save();
    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(recordsApi.setVisibility).not.toHaveBeenCalled();
  });

  it("says so when the details were saved and this wasn't", async () => {
    vi.mocked(recordsApi.setVisibility).mockRejectedValueOnce({ response: { status: 500, data: {} } });
    const { onSaved } = renderDialog(undefined, undefined, { ...proposal, proposal_visibility: "discoverable" });
    await userEvent.click(await box());
    await save();
    expect(await screen.findByRole("alert")).toHaveTextContent("Your details were saved, but who can find this proposal wasn't changed.");
    expect(onSaved).not.toHaveBeenCalled();
    // Closing now still puts the saved details on the page.
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(onSaved).toHaveBeenCalledTimes(1);
  });

  it("isn't offered where the server doesn't offer it", async () => {
    renderDialog(undefined, undefined, { ...proposal, capabilities: ["edit_details"] });
    await screen.findByRole("textbox", { name: /Title/ });
    expect(screen.queryByRole("checkbox", { name: /Discoverable/ })).not.toBeInTheDocument();
  });
});
