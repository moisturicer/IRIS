/**
 * The Publish dialog (IR-408; spec §4.4, Appendix F · F3).
 *
 * Rendered against a mocked API that returns contract-shaped payloads, and
 * driven through the accessible tree. Each `describe` is one acceptance
 * criterion; the browser checks (viewports, keyboard-only run) are recorded on
 * the PR, because jsdom has no layout.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useLocation, useNavigate, type NavigateFunction } from "react-router-dom";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { makeUser } from "@/test/authFixtures";
import { pretendLaidOut } from "@/test/layout";
import { act, fireEvent, renderScreen, screen, userEvent, waitFor, within } from "@/test/render";
import { ROLES } from "@/lib/constants";
import { useAuthStore } from "@/store/auth.store";

import { CONSENT_TEXT } from "@/features/records/consentFixture";

import { PublishDialog } from "./PublishDialog";

/** Where the router is, read by role and name. */
function Address() {
  const { pathname, search } = useLocation();
  return <output aria-label="Address">{pathname}{search}</output>;
}

vi.mock("@/api/records", () => ({
  recordsApi: {
    recordTypes: vi.fn(),
    classifications: vi.fn(),
    pscedList: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    uploadManuscript: vi.fn(),
    submit: vi.fn(),
    detail: vi.fn(),
    delete: vi.fn(),
    metadataSuggestions: vi.fn(),
    retryExtraction: vi.fn(),
    duplicateMatches: vi.fn(),
    acknowledgeDuplicates: vi.fn(),
    setVisibility: vi.fn(),
  },
}));

vi.mock("@/features/records/paper-view/PaperPdfReader", () => ({
  PaperPdfReader: ({ scrollToPage, highlightRegions }: { scrollToPage: number | null; highlightRegions: unknown[] }) => (
    <>
      <p>Shared authenticated PDF reader</p>
      {scrollToPage != null && <p>Reader at page {scrollToPage}, {highlightRegions.length} highlighted</p>}
    </>
  ),
}));

// Owners are found by name through Discover's people search (IR-1386).
vi.mock("@/api/people", () => ({
  peopleApi: { search: vi.fn(() => Promise.resolve({ data: { count: 1, next: null, results: [{
    id: 77, first_name: "Ben", middle_initial: "", last_name: "Cruz", role_label: "Student",
    college_name: "College of Computer Studies", department_name: "Computer Science", course_name: "BSCS",
    photo_url: null, published_paper_count: 0,
  }] } })) },
}));

vi.mock("@/api/accounts", () => ({
  accountsApi: { listAdvisers: vi.fn() },
}));

vi.mock("@/api/documents", () => ({
  documentsApi: { slots: vi.fn(), slotsForRecord: vi.fn(), upload: vi.fn() },
}));

// Where else it was published (IR-1412): the real labels, a mocked list and add.
vi.mock("@/api/publicationEntries", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/api/publicationEntries")>()),
  publicationEntriesApi: { list: vi.fn(), add: vi.fn(), edit: vi.fn(), remove: vi.fn() },
}));

vi.mock("@/api/guidelines", () => ({
  guidelinesApi: {
    list: vi.fn(),
    advisersTemplates: vi.fn(),
    downloadManuscriptTemplate: vi.fn(),
    downloadRequirementTemplate: vi.fn(),
    downloadAdviserTemplate: vi.fn(),
  },
}));

const { recordsApi } = await import("@/api/records");
const { accountsApi } = await import("@/api/accounts");
const { documentsApi } = await import("@/api/documents");
const { guidelinesApi } = await import("@/api/guidelines");
const { publicationEntriesApi } = await import("@/api/publicationEntries");
type PublicationEntry = import("@/api/publicationEntries").PublicationEntry;

const SELF_ID = 7;

function page<T>(results: T[]) {
  return { data: { count: results.length, next: null, previous: null, results } };
}

const TYPES = [
  { id: 1, name: "Proposal" },
  { id: 2, name: "Thesis / Research" },
  { id: 3, name: "Project" },
];

// What RDCO asks a Thesis / Research for, from Guidelines' list (IR-973).
const APPROVAL = 31;
const PATENT_SEARCH = 32;
const GUIDE = [
  { id: 1, name: "Proposal", description: "", manuscript: { description: "", template_name: "proposal-format.docx" }, requirements: [] },
  {
    id: 2, name: "Thesis / Research", description: "",
    manuscript: { description: "Upload the complete manuscript as a PDF.", template_name: "thesis-format.docx" },
    requirements: [
      { id: APPROVAL, name: "Approval Sheet", is_required: true, description: "Complete the signed approval sheet and include it with your submission. Check https://example.edu/approval for signature instructions and make sure every panel member has signed before uploading.", template_name: "approval-sheet.docx" },
      { id: PATENT_SEARCH, name: "Patent Search Report", is_required: false, description: "", template_name: "" },
    ],
  },
  { id: 3, name: "Project", description: "", manuscript: { description: "", template_name: "" }, requirements: [] },
];

/** The draft's own slots, as `records/<id>/slots/` answers; an upload adds a version. */
let draftSlots: Array<Record<string, unknown>>;
function draftSlot(id: number, name: string, isRequired: boolean) {
  return { id, name, record_type: 2, is_required: isRequired, description: "", position: id, template_name: "", hidden: false, uploads: [] };
}

/** Advisers' shown Templates: two of Maria Santos's, and another Adviser's. */
const SHARED = [
  { id: 81, title: "Proposal format", description: "Use the 2026 layout.", file_name: "santos-format.docx", position: 1, updated_at: "2026-11-01T00:00:00Z", shared_by: { id: 21, name: "Maria C. Santos" } },
  { id: 82, title: "Budget sheet", description: "", file_name: "santos-budget.xlsx", position: 2, updated_at: "2026-11-01T00:00:00Z", shared_by: { id: 21, name: "Maria C. Santos" } },
  { id: 83, title: "Lab rules", description: "", file_name: "cruz-lab.docx", position: 1, updated_at: "2026-11-01T00:00:00Z", shared_by: { id: 99, name: "Jose Cruz" } },
];

const ADVISERS = [
  makeUser({ id: 21, first_name: "Maria", middle_initial: "C.", last_name: "Santos", role_name: ROLES.ADVISER, department_name: "Computer Science" }),
  makeUser({ id: SELF_ID, first_name: "Ada", middle_initial: "", last_name: "Reyes", role_name: ROLES.ADVISER }),
];

function pdf(name = "My_Clearance-Study.pdf", bytes = 2048) {
  return new File([new Uint8Array(bytes)], name, { type: "application/pdf" });
}

/** A promise the test settles by hand, to hold an upload mid-flight. */
function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

function draftDetail(overrides: Record<string, unknown> = {}) {
  return {
    id: 42,
    title: "My Clearance Study",
    abstract: "",
    abstract_file: "/api/v1/records/42/manuscript/",
    year_accomplished: null,
    record_type: "Thesis / Research",
    classification: null,
    psced: null,
    adviser: null,
    authors: [],
    is_ip: false,
    requires_ethics_review: false,
    for_commercialization: false,
    pipeline_status: "draft",
    current_holders: [],
    // The server always lists the owners, the author among them (IR-1312:
    // without them the form held an owner list the draft never had).
    owners: [{ user: SELF_ID, email: "ada@cit.edu" }],
    // Every paper starts embargoed with no date (IR-882).
    embargo: { state: "active", until: null },
    ...overrides,
  };
}

const COMPLETE = {
  title: "Clearance-aware resubmission in a research office",
  abstract: "An abstract that is comfortably longer than the thirty-character minimum.",
  year_accomplished: 2026,
  adviser: 21,
  authors: [{ id: 1, name: "Ada Reyes", role: null }],
};

/** A `metadata-suggestions` reply (IR-406's contract). */
function suggestions(state: string, found: { title?: string; abstract?: string } = {}) {
  return {
    data: {
      state,
      suggestions: { title: found.title ?? null, abstract: found.abstract ?? null },
      source: "pdf_structure",
    },
  };
}

let entriesAdded: PublicationEntry[] = [];

beforeEach(() => {
  entriesAdded = [];
  vi.mocked(publicationEntriesApi.list).mockImplementation(() => Promise.resolve({ data: structuredClone(entriesAdded) }) as never);
  vi.mocked(publicationEntriesApi.add).mockImplementation((_record, fields) => {
    const entry = { id: 70 + entriesAdded.length, ...fields, kind_label: "Journal", level_label: "", state: "with_submission" as const, state_label: "Public once the paper is published", proposed: null };
    entriesAdded.push(entry);
    return Promise.resolve({ data: entry }) as never;
  });
  draftSlots = [draftSlot(APPROVAL, "Approval Sheet", true), draftSlot(PATENT_SEARCH, "Patent Search Report", false)];
  vi.mocked(documentsApi.slotsForRecord).mockImplementation(() => Promise.resolve({ data: structuredClone(draftSlots) }) as never);
  vi.mocked(documentsApi.upload).mockImplementation((_record, slotId, file) => {
    draftSlots = draftSlots.map((slot) => slot.id === slotId
      ? { ...slot, uploads: [{ id: 600, record: 42, slot: slotId, slot_name: slot.name, file: `uploads/${file.name}`, version: 1, status: null, status_name: null, uploaded_by: SELF_ID, uploaded_by_name: "Ada Reyes", created_at: "2026-11-20T02:00:00Z", reviews: [], delete_refused: null }] }
      : slot);
    return Promise.resolve({ data: { upload: { id: 600 }, extraction: { id: 1, status: "queued" } } }) as never;
  });
  vi.mocked(guidelinesApi.list).mockResolvedValue({ data: GUIDE } as never);
  vi.mocked(guidelinesApi.advisersTemplates).mockResolvedValue({ data: SHARED } as never);
  vi.mocked(recordsApi.recordTypes).mockResolvedValue(page(TYPES) as never);
  vi.mocked(recordsApi.classifications).mockResolvedValue(page([{ id: 5, name: "Computing" }]) as never);
  vi.mocked(recordsApi.pscedList).mockResolvedValue(page([{ id: 9, name: "Information Technology" }]) as never);
  vi.mocked(accountsApi.listAdvisers).mockResolvedValue(page(ADVISERS) as never);
  vi.mocked(recordsApi.create).mockResolvedValue({ data: { id: 42 } } as never);
  vi.mocked(recordsApi.update).mockResolvedValue({ data: { id: 42 } } as never);
  vi.mocked(recordsApi.uploadManuscript).mockResolvedValue({ data: { id: 42 } } as never);
  vi.mocked(recordsApi.submit).mockResolvedValue({ data: { detail: "Submitted." } } as never);
  vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail() } as never);
  // Ready with nothing found: no chip and no line, so tests of other criteria see
  // Details exactly as before prefill existed.
  vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(suggestions("ready") as never);
  vi.mocked(recordsApi.duplicateMatches).mockResolvedValue({ data: { exact: [], likely: [], acknowledged: false } } as never);
  vi.mocked(recordsApi.acknowledgeDuplicates).mockResolvedValue({ data: { acknowledged: true, matches: [] } } as never);
  useAuthStore.setState({
    user: makeUser({ id: SELF_ID, first_name: "Ada", last_name: "Reyes", role_name: ROLES.ADVISER, can_author: true }),
  });
});

afterEach(() => {
  vi.clearAllMocks();
  vi.unstubAllGlobals();
});

function openPublish() {
  return renderScreen(<PublishDialog />, { route: "/?publish=new" });
}

/** A new submission, at the manuscript step it opens on. */
async function openNew() {
  const view = openPublish();
  await screen.findByRole("radio", { name: /Proposal/ });
  return view;
}

it.each(["draft", "types"])("announces a rate limit while loading Publish %s", async (source) => {
  const failure = { response: { status: 429, headers: { "retry-after": "61" } } };
  if (source === "draft") vi.mocked(recordsApi.detail).mockRejectedValueOnce(failure);
  else vi.mocked(recordsApi.recordTypes).mockRejectedValueOnce(failure);
  renderScreen(<PublishDialog />, { route: "/?publish=42" });
  expect(await screen.findByRole("alert")).toHaveTextContent("Too many requests — try again in about 2 minutes.");
});

it("opens a continuation in Publish, requires its manuscript, and keeps copied details editable", async () => {
  vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail({
    ...COMPLETE, abstract_file: null,
    keywords: ["clearance"], owners: [{ user: SELF_ID, email: "ada@cit.edu" }],
    lineage: { derived_from: { id: 12, title: "Proposal", record_type_name: "Proposal" }, continued_as: null },
  }) } as never);
  const user = userEvent.setup();
  renderScreen(<PublishDialog />, { route: "/?publish=42" });
  await screen.findByRole("button", { name: /^Upload manuscript/ });
  await user.click(screen.getByRole("button", { name: "Continue" }));
  expect(screen.getByRole("alert")).toHaveTextContent("Upload your manuscript as a PDF to continue.");
  expect(screen.queryByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ })).not.toBeInTheDocument();
  dropFile(pdf("full-thesis.pdf"));
  await screen.findByText(/uploaded/i, { selector: "p" });
  await user.click(screen.getByRole("button", { name: "Continue" }));
  expect(screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ })).toHaveValue(COMPLETE.title);
  expect(screen.getByRole("textbox", { name: /^(Abstract|Proposal summary|Project summary)/ })).toHaveValue(COMPLETE.abstract);
  expect(screen.getByRole("spinbutton", { name: /Year \(completed\)/ })).toBeRequired();
  expect(screen.getByRole("textbox", { name: "Keywords" })).toHaveValue("clearance");
  // Changed deliberately for IR-1386: owners are tags found by name and sent
  // as account ids, not typed emails.
  expect(screen.getByRole("list", { name: "Owners" })).toHaveTextContent("ada@cit.edu");
  await user.clear(screen.getByRole("textbox", { name: "Keywords" }));
  await user.type(screen.getByRole("textbox", { name: "Keywords" }), "workflow, review");
  await user.type(screen.getByRole("combobox", { name: "Add an owner" }), "Ben");
  await screen.findByRole("option", { name: /Ben Cruz/ });
  await user.keyboard("{Enter}");
  expect(screen.getByRole("list", { name: "Owners" })).toHaveTextContent("Ben Cruz");
  await user.click(screen.getByRole("button", { name: "Continue" }));
  expect(recordsApi.update).toHaveBeenCalledWith(42, expect.objectContaining({
    keywords: ["workflow", "review"], owner_ids: [SELF_ID, 77],
  }));
  expect(recordsApi.create).not.toHaveBeenCalled();
  expect(recordsApi.uploadManuscript).toHaveBeenCalledWith(42, expect.any(File), expect.any(Object));
});

async function chooseType(user: ReturnType<typeof userEvent.setup>, name: RegExp) {
  await user.click(await screen.findByRole("radio", { name }));
}

function dropFile(file: File) {
  fireEvent.drop(screen.getByRole("button", { name: /^Upload manuscript/ }), {
    dataTransfer: { files: [file] },
  });
}

/** Step 1 done: a type chosen and a manuscript uploaded. */
async function completeManuscript(user: ReturnType<typeof userEvent.setup>, type: RegExp = /Thesis \/ Research/) {
  await chooseType(user, type);
  dropFile(pdf());
  await screen.findByText(/uploaded/i, { selector: "p" });
  await user.click(screen.getByRole("button", { name: "Continue" }));
  await screen.findByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
}

async function chooseAdviser(user: ReturnType<typeof userEvent.setup>, name: string) {
  const combobox = screen.getByRole("combobox", { name: /Adviser/ });
  await user.click(combobox);
  await user.type(combobox, name.split(" ")[0]);
  await user.click(await screen.findByRole("option", { name: new RegExp(name) }));
}

/** Step 2 filled with valid values. */
async function fillDetails(user: ReturnType<typeof userEvent.setup>) {
  const title = screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
  await user.clear(title);
  await user.type(title, COMPLETE.title);
  await user.type(screen.getByRole("textbox", { name: /^(Abstract|Proposal summary|Project summary)/ }), COMPLETE.abstract);
  await chooseAdviser(user, "Maria C. Santos");
}

/** Step 2 filled and continued to step 3, Documents. */
async function toDocuments(user: ReturnType<typeof userEvent.setup>) {
  await fillDetails(user);
  await user.click(screen.getByRole("button", { name: "Continue" }));
  await screen.findByRole("list", { name: "Documents" });
}

/** Steps 2 and 3 done, adding no document: continued to the review. */
async function completeDetails(user: ReturnType<typeof userEvent.setup>) {
  await toDocuments(user);
  await user.click(screen.getByRole("button", { name: "Continue" }));
  await screen.findByRole("button", { name: "Submit for review" });
}

describe("opening", () => {
  it("is a labelled dialog that opens on step 1 of 4, asking nothing about an embargo", async () => {
    await openNew();

    const dialog = await screen.findByRole("dialog", { name: "Publish your research" });
    expect(await within(dialog).findByRole("list", { name: "Publish steps" })).toBeInTheDocument();
    expect(await screen.findByRole("radio", { name: /Proposal/ })).toBeInTheDocument();
    expect(screen.queryByRole("radiogroup", { name: /embargo/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Back" })).not.toBeInTheDocument();
  });

  // IR-1096: the server's `can_author` decides, and a link that reaches Publish
  // without it says why instead of showing nothing.
  it("explains why Publish isn't available to someone the server says cannot author, and starts nothing", async () => {
    useAuthStore.setState({ user: makeUser({ role_name: ROLES.KTTO, can_author: false }) });
    openPublish();

    const dialog = await screen.findByRole("dialog", { name: "Publishing isn't available to your account" });
    expect(within(dialog).getByText(/can.t start a submission/)).toBeInTheDocument();
    expect(screen.queryByRole("dialog", { name: "Publish your research" })).not.toBeInTheDocument();
    expect(recordsApi.recordTypes).not.toHaveBeenCalled();
    expect(recordsApi.create).not.toHaveBeenCalled();
  });

  it("treats a payload with no can_author as unable to author, whatever the role", async () => {
    useAuthStore.setState({ user: makeUser({ role_name: ROLES.STUDENT }) });
    openPublish();

    expect(await screen.findByRole("dialog", { name: "Publishing isn't available to your account" })).toBeInTheDocument();
    expect(screen.queryByRole("radio", { name: /Proposal/ })).not.toBeInTheDocument();
  });

  it("closes that explanation, which clears the Publish link and returns the person to where they were", async () => {
    const user = userEvent.setup();
    useAuthStore.setState({ user: makeUser({ role_name: ROLES.ITSO, can_author: false }) });
    openPublish();

    const dialog = await screen.findByRole("dialog", { name: "Publishing isn't available to your account" });
    await user.click(within(dialog).getByRole("button", { name: "Close" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });

  it("opens for anyone the server says can author, whatever their role", async () => {
    useAuthStore.setState({ user: makeUser({ role_name: ROLES.RDCO, can_author: true }) });
    await openNew();
    expect(screen.getByRole("dialog", { name: "Publish your research" })).toBeInTheDocument();
  });

  it("passes axe on the first step", async () => {
    const { container } = await openNew();
    await screen.findByRole("radio", { name: /Proposal/ });

    await expectNoBlockingA11yViolations(container);
  });
});

describe("record types (invariant 7)", () => {
  it("offers Thesis / Research and Project directly, with no Proposal behind them", async () => {
    const user = userEvent.setup();
    await openNew();

    await chooseType(user, /Project/);
    expect(screen.getByRole("radio", { name: /Project/ })).toBeChecked();
    await chooseType(user, /Thesis \/ Research/);
    expect(screen.getByRole("radio", { name: /Thesis \/ Research/ })).toBeChecked();
    expect(screen.getByRole("radio", { name: /Thesis \/ Research/ })).toBeEnabled();
  });
});

describe("Guidelines (IR-974)", () => {
  it("links to what each type needs in a new tab, so the dialog stays, and to the chosen type's section", async () => {
    const user = userEvent.setup();
    await openNew();

    const link = screen.getByRole("link", { name: /What each record type needs.*opens in a new tab/ });
    expect(link).toHaveAttribute("href", "/guidelines");
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", expect.stringContaining("noopener"));

    await chooseType(user, /Thesis \/ Research/);
    expect(screen.getByRole("link", { name: /What a Thesis \/ Research needs.*opens in a new tab/ }))
      .toHaveAttribute("href", "/guidelines#thesis-research");
  });
});

describe("a file drop", () => {
  it("creates exactly one draft, titled from the file name and typed", async () => {
    const user = userEvent.setup();
    await openNew();

    await chooseType(user, /Thesis \/ Research/);
    dropFile(pdf());

    await screen.findByText(/uploaded/i, { selector: "p" });
    expect(recordsApi.create).toHaveBeenCalledTimes(1);
    // The title made from the file name is saved as a placeholder (IR-833).
    expect(recordsApi.create).toHaveBeenCalledWith({
      title: "My Clearance Study", record_type: 2, metadata_sources: { title: { state: "placeholder" } },
    });
    expect(recordsApi.uploadManuscript).toHaveBeenCalledWith(42, expect.any(File), expect.any(Object));
  });

  it("is not possible before a type is chosen", async () => {
    await openNew();
    const zone = await screen.findByRole("button", { name: /^Upload manuscript/ });

    expect(zone).toHaveAttribute("aria-disabled", "true");
    dropFile(pdf());
    expect(recordsApi.create).not.toHaveBeenCalled();
  });

  it("refuses a file that is not a PDF before anything is sent", async () => {
    const user = userEvent.setup();
    await openNew();

    await chooseType(user, /Project/);
    dropFile(new File(["x"], "notes.docx", { type: "application/msword" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/not an accepted file/);
    expect(recordsApi.create).not.toHaveBeenCalled();
  });
});

describe("upload progress", () => {
  it("is announced and shown as a progress bar", async () => {
    const user = userEvent.setup();
    const upload = deferred<unknown>();
    // A holder, not a `let`: TypeScript does not see an assignment made inside
    // a callback, and would type a bare variable as never-assigned.
    const progress: { report?: (percent: number) => void } = {};
    vi.mocked(recordsApi.uploadManuscript).mockImplementation((_id, _file, options) => {
      progress.report = options?.onProgress;
      return upload.promise as never;
    });
    await openNew();

    await chooseType(user, /Thesis \/ Research/);
    dropFile(pdf());

    expect(await screen.findByText("Uploading My_Clearance-Study.pdf", { selector: "[role=status]" })).toBeInTheDocument();
    await waitFor(() => expect(progress.report).toBeDefined());
    progress.report?.(40);
    await waitFor(() =>
      expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "40"),
    );

    upload.resolve({ data: { id: 42 } });
    expect(await screen.findByText("My_Clearance-Study.pdf uploaded", { selector: "[role=status]" })).toBeInTheDocument();
  });
});

describe("a failed upload", () => {
  it("offers the matching draft when renamed bytes conflict and keeps the new draft for retry", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.uploadManuscript).mockRejectedValueOnce({
      response: { status: 409, data: { code: "exact_duplicate", detail: "Already attached.", matches: [
        { id: 17, title: "My earlier draft", url: "/records/17", action: "resume_draft" },
      ] } },
    });
    await openNew();
    await chooseType(user, /Thesis \/ Research/);
    dropFile(pdf("renamed.pdf"));
    const resume = await screen.findByRole("link", { name: "Resume draft: My earlier draft" });
    expect(resume).toHaveAttribute("href", "/?publish=17");
    resume.focus();
    expect(resume).toHaveFocus();
    expect(screen.getByRole("radio", { name: /Thesis \/ Research/ })).toBeChecked();
    await user.click(screen.getByRole("button", { name: "Retry upload" }));
    expect(recordsApi.create).toHaveBeenCalledTimes(1);
  });

  it("retries with the same file and type, without creating a second draft", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.uploadManuscript)
      .mockRejectedValueOnce({ response: { status: 500, data: { detail: "Storage is unavailable." } } })
      .mockResolvedValueOnce({ data: { id: 42 } } as never);
    await openNew();

    await chooseType(user, /Thesis \/ Research/);
    dropFile(pdf());

    expect(await screen.findByRole("alert")).toHaveTextContent("Storage is unavailable.");
    await user.click(screen.getByRole("button", { name: "Retry upload" }));

    await screen.findByText(/uploaded/i, { selector: "p" });
    expect(recordsApi.create).toHaveBeenCalledTimes(1);
    expect(recordsApi.uploadManuscript).toHaveBeenCalledTimes(2);
    const [[, first], [, second]] = vi.mocked(recordsApi.uploadManuscript).mock.calls;
    expect(second).toBe(first);
    expect(screen.getByRole("radio", { name: /Thesis \/ Research/ })).toBeChecked();
  });

  it("shows the server's reason for refusing the file", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.uploadManuscript).mockRejectedValueOnce({
      response: { status: 400, data: { abstract_file: ["Only PDF files are accepted."] } },
    });
    await openNew();

    await chooseType(user, /Project/);
    dropFile(pdf());

    expect(await screen.findByRole("alert")).toHaveTextContent("Only PDF files are accepted.");
  });
});

describe("Continue on step 1", () => {
  it("is never disabled for what is missing: pressing it names the missing field", async () => {
    const user = userEvent.setup();
    await openNew();

    const next = screen.getByRole("button", { name: "Continue" });
    expect(next).toBeEnabled();
    await user.click(next);

    expect(screen.getByText("Choose what you're publishing.")).toBeInTheDocument();
    expect(screen.getByText("Upload your manuscript as a PDF to continue.")).toBeInTheDocument();
    expect(screen.getByRole("radiogroup", { name: /What are you publishing/ })).toBeInvalid();
    expect(recordsApi.create).not.toHaveBeenCalled();
  });

  it("clears the type's error once a type is chosen, and keeps the manuscript's until it is uploaded", async () => {
    const user = userEvent.setup();
    await openNew();
    await user.click(screen.getByRole("button", { name: "Continue" }));

    await chooseType(user, /Thesis \/ Research/);

    expect(screen.queryByText("Choose what you're publishing.")).not.toBeInTheDocument();
    expect(screen.getByText("Upload your manuscript as a PDF to continue.")).toBeInTheDocument();
  });

  it("says the upload is still running when pressed mid-upload, and goes on once it succeeds", async () => {
    const user = userEvent.setup();
    const upload = deferred<unknown>();
    vi.mocked(recordsApi.uploadManuscript).mockReturnValue(upload.promise as never);
    await openNew();

    await chooseType(user, /Thesis \/ Research/);
    dropFile(pdf());
    await screen.findByRole("progressbar");
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(screen.getByText("Your manuscript is still uploading. Continue when it finishes.")).toBeInTheDocument();

    upload.resolve({ data: { id: 42 } });
    await screen.findByText(/uploaded/i, { selector: "p" });
    expect(screen.queryByText(/still uploading/)).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Continue" }));
    await screen.findByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
  });

  it("saves a changed type onto the draft", async () => {
    const user = userEvent.setup();
    await openNew();

    await chooseType(user, /Thesis \/ Research/);
    dropFile(pdf());
    await screen.findByText(/uploaded/i, { selector: "p" });
    await chooseType(user, /Project/);
    await user.click(screen.getByRole("button", { name: "Continue" }));

    await screen.findByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
    expect(recordsApi.update).toHaveBeenCalledWith(42, { record_type: 3 });
    expect(recordsApi.create).toHaveBeenCalledTimes(1);
  });
});

describe("the adviser", () => {
  it("cannot be yourself, and the list says why", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    const combobox = screen.getByRole("combobox", { name: /Adviser/ });
    await user.click(combobox);
    await user.type(combobox, "Ada");
    const self = await screen.findByRole("option", { name: /Ada Reyes/ });

    expect(self).toHaveAttribute("aria-disabled", "true");
    expect(self).toHaveTextContent("You can't be your own adviser");
    await user.click(self);
    expect(combobox).toHaveValue("Ada");
  });

  it("skips yourself when moving through the list by keyboard", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    const combobox = screen.getByRole("combobox", { name: /Adviser/ });
    await user.click(combobox);
    await user.keyboard("{ArrowDown}{ArrowDown}{Enter}");

    expect(combobox).toHaveValue("Maria C. Santos");
  });

  it.each([/Proposal/, /Thesis \/ Research/, /Project/])("requires an adviser for %s", async (type) => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user, type);

    await user.type(screen.getByRole("textbox", { name: /^(Abstract|Proposal summary|Project summary)/ }), COMPLETE.abstract);
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByText("Choose your adviser.")).toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole("combobox", { name: /Adviser/ })).toHaveFocus());
    expect(recordsApi.update).not.toHaveBeenCalled();
  });
});

describe("IR-834 manuscript preview", () => {
  it("shows the accepted Manuscript beside Details and fetches it through the authenticated reader", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    expect(await screen.findByRole("region", { name: /Manuscript preview/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Details" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Preview" })).toBeInTheDocument();
    expect(screen.getByText("Shared authenticated PDF reader")).toBeInTheDocument();
  });

  it("keeps the preceding accepted Manuscript when a replacement is rejected", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    await user.click(screen.getByRole("button", { name: "Back" }));
    await user.click(screen.getByRole("button", { name: "Replace file" }));

    vi.mocked(recordsApi.uploadManuscript).mockRejectedValueOnce({
      response: { status: 400, data: { abstract_file: ["This replacement PDF was rejected."] } },
    });
    dropFile(pdf("rejected-replacement.pdf"));

    expect(await screen.findByRole("alert")).toHaveTextContent("This replacement PDF was rejected.");
    expect(screen.getByText("My_Clearance-Study.pdf", { exact: true })).toBeInTheDocument();

    const continueButton = screen.getByRole("button", { name: "Continue" });
    expect(continueButton).toBeEnabled();

    await user.click(continueButton);
    expect(await screen.findByRole("region", { name: /Manuscript preview/i })).toBeInTheDocument();
    expect(screen.getByText("Shared authenticated PDF reader")).toBeInTheDocument();
  });
});

describe("Details", () => {
  it("asks Proposal details without completion or publication years and submits without them", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user, /Proposal/);

    expect(screen.getByRole("textbox", { name: /^Proposal title/ })).toHaveValue("My Clearance Study");
    expect(screen.getByRole("textbox", { name: /^Proposal summary/ })).toBeRequired();
    expect(screen.getByRole("textbox", { name: /^Authors or team members/ })).toBeRequired();
    expect(screen.queryByRole("spinbutton", { name: /Year \(completed\)/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("spinbutton", { name: "Publication year" })).not.toBeInTheDocument();

    await user.click(screen.getByText("More details"));
    expect(screen.getByRole("combobox", { name: /^Research origin/ })).toBeInTheDocument();
    expect(screen.getByRole("group", { name: "Flag for your adviser" })).toHaveTextContent("information for your Adviser");
    expect(screen.queryByRole("checkbox", { name: /commercial potential/ })).not.toBeInTheDocument();
    await user.type(screen.getByRole("textbox", { name: /^Proposal summary/ }), COMPLETE.abstract);
    await chooseAdviser(user, "Maria C. Santos");
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByRole("list", { name: "Documents" })).toBeInTheDocument();
    expect(recordsApi.update).toHaveBeenCalledWith(42, expect.objectContaining({
      year_accomplished: null,
      publication_year: null,
      abstract: COMPLETE.abstract,
    }));
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(await screen.findByRole("button", { name: "Submit for review" })).toBeEnabled();
    expect(within(screen.getByRole("region", { name: "Details" })).queryByText("Year (completed)")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Submit for review" }));
    await waitFor(() => expect(recordsApi.submit).toHaveBeenCalledWith(42));
  });

  it.each([/Thesis \/ Research/, /Project/])("still requires a completion year for %s", async (type) => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user, type);
    await user.clear(screen.getByRole("spinbutton", { name: /Year \(completed\)/ }));
    await fillDetails(user);
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByText("Year is required.")).toBeInTheDocument();
    expect(recordsApi.update).not.toHaveBeenCalled();
  });

  it("shows publication year only after the author confirms prior publication and includes it in review", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await user.click(screen.getByText("More details"));

    expect(screen.queryByRole("spinbutton", { name: "Publication year" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("checkbox", { name: "This work has already been published" }));
    const publicationYear = screen.getByRole("spinbutton", { name: "Publication year" });
    expect(publicationYear).toBeRequired();
    await user.type(publicationYear, "2024");
    await user.selectOptions(screen.getByRole("combobox", { name: /^Research origin/ }), "synthetic");
    await completeDetails(user);

    const details = screen.getByRole("region", { name: "Details" });
    expect(within(details).getByText("Research origin")).toBeInTheDocument();
    expect(within(details).getByText("Synthetic (demonstration or test)")).toBeInTheDocument();
    expect(within(details).getByText("Publication year")).toBeInTheDocument();
    expect(within(details).getByText("2024")).toBeInTheDocument();
  });

  it("starts with the provisional title and the author's own name", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    expect(screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ })).toHaveValue("My Clearance Study");
    expect(screen.getByRole("list", { name: "Authors added" })).toHaveTextContent("Ada Reyes");
  });

  it("patches the draft on Continue", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await user.click(screen.getByText("More details"));
    await user.click(screen.getByRole("checkbox", { name: /human participants/ }));
    await completeDetails(user);

    expect(recordsApi.update).toHaveBeenCalledWith(
      42,
      expect.objectContaining({
        title: COMPLETE.title,
        abstract: COMPLETE.abstract,
        adviser: 21,
        authors: ["Ada Reyes"],
        year_accomplished: new Date().getFullYear(),
        requires_ethics_review: true,
        is_ip: false,
      }),
    );
    // Rule change, 2026-10-06 (lead): hints are hints. The author picks no
    // office (ADR-032), so Publish writes no requested_* flag.
    const [, payload] = vi.mocked(recordsApi.update).mock.calls[0];
    expect(Object.keys(payload).filter((key) => key.startsWith("requested_"))).toEqual([]);
  });

  it("links each error to its field and focuses the first", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await user.clear(screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ }));
    await user.click(screen.getByRole("button", { name: "Continue" }));

    const title = screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
    await waitFor(() => expect(title).toHaveFocus());
    expect(title).toHaveAttribute("aria-invalid", "true");
    expect(title).toHaveAccessibleDescription("Title must be at least 5 characters.");
  });

  it("Tab from a closed More details reaches Back, not the fields hidden inside it", async () => {
    // IR-516: the same MetadataForm and Modal trap as Edit details.
    const layout = pretendLaidOut();
    try {
      const user = userEvent.setup();
      await openNew();
      await completeManuscript(user);

      screen.getByText("More details").closest("summary")!.focus();
      await user.tab();

      // Changed deliberately by IR-1412: "Also published in" now sits between
      // More details and the footer, so its button comes first, then Back.
      expect(await screen.findByRole("button", { name: "Add where it was published" })).toHaveFocus();
      await user.tab();
      expect(screen.getByRole("button", { name: "Back" })).toHaveFocus();
    } finally {
      layout.mockRestore();
    }
  });

  it("adds where else the paper was published, going with the submission, and Review lists it (IR-1412)", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    const section = await screen.findByRole("region", { name: /Also published in/ });
    expect(within(section).getByText(/RDCO checks each one before it appears/)).toBeInTheDocument();
    await user.click(within(section).getByRole("button", { name: "Add where it was published" }));
    const form = await screen.findByRole("dialog", { name: "Add where it was published" });
    expect(within(form).getByText(/goes with your submission/)).toBeInTheDocument();
    await user.type(within(form).getByRole("textbox", { name: "Where it was published" }), "ACM Digital Library");
    await user.type(within(form).getByRole("textbox", { name: "DOI" }), "10.1145/3600000");
    await user.click(within(form).getByRole("button", { name: "Save" }));

    expect(publicationEntriesApi.add).toHaveBeenCalledWith(42, expect.objectContaining({ venue: "ACM Digital Library" }));
    expect(await within(section).findByText("ACM Digital Library")).toBeInTheDocument();
    expect(within(section).getByText(/Goes with your submission/)).toBeInTheDocument();

    await completeDetails(user);
    const details = screen.getByRole("region", { name: "Details" });
    expect(await within(details).findByText(/ACM Digital Library \(\d{4}\)/)).toBeInTheDocument();
  });

  it("asks nothing about other publications for a Proposal", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user, /Proposal/);

    expect(screen.queryByRole("region", { name: /Also published in/ })).not.toBeInTheDocument();
    expect(publicationEntriesApi.list).not.toHaveBeenCalled();
  });

  it("passes axe with More details open", async () => {
    const user = userEvent.setup();
    const { container } = await openNew();
    await completeManuscript(user);
    await user.click(screen.getByText("More details"));

    await expectNoBlockingA11yViolations(container);
  });
});

describe("the review", () => {
  it("shows every value entered, and Edit returns to its step", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);

    const dialog = screen.getByRole("dialog");
    for (const text of [
      "Thesis / Research",
      "My_Clearance-Study.pdf",
      COMPLETE.title,
      COMPLETE.abstract,
      "Maria C. Santos",
      "Ada Reyes",
      String(new Date().getFullYear()),
    ]) {
      // Changed deliberately for IR-1386: "Ada Reyes" is the author and also,
      // as the one who started the draft, its owner, so it shows twice.
      expect(within(dialog).getAllByText(text).length).toBeGreaterThan(0);
    }

    await user.click(screen.getByRole("button", { name: "Edit details" }));
    expect(await screen.findByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ })).toHaveValue(COMPLETE.title);

    await user.click(screen.getByRole("button", { name: "Back" }));
    expect(await screen.findByRole("radio", { name: /Thesis \/ Research/ })).toBeChecked();
  });

  it("opens More details from Edit hints", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);

    await user.click(screen.getByRole("button", { name: "Edit hints" }));

    expect(await screen.findByRole("checkbox", { name: /intellectual property/ })).toBeVisible();
  });

  it("passes axe", async () => {
    const user = userEvent.setup();
    const { container } = await openNew();
    await completeManuscript(user);
    await completeDetails(user);

    await expectNoBlockingA11yViolations(container);
  });
});

// IR-973 (ADR-063 decision 6): step 3 lists the type's documents as the same
// compact rows the Documents tab draws. It replaces IR-408's "asks for no
// supporting documents anywhere": a label never blocks submitting (decision 3).
describe("documents", () => {
  const row = (name: string) => screen.getByRole("group", { name });
  const dropOn = (name: string, file: File) =>
    fireEvent.drop(within(row(name)).getByRole("button", { name: new RegExp(`^Upload ${name}`) }), {
      dataTransfer: { files: [file] },
    });

  it("lists the type's documents after Details, each labelled, with its Template", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await toDocuments(user);

    expect(screen.getByRole("list", { name: "Publish steps" })).toHaveTextContent("Step 3: Documents");
    const names = within(screen.getByRole("list", { name: "Documents" })).getAllByRole("heading").map((h) => h.textContent);
    expect(names).toEqual(["Manuscript", "Approval Sheet", "Patent Search Report"]);
    expect(await within(row("Manuscript")).findByText("Required to submit")).toBeInTheDocument();
    expect(within(row("Manuscript")).getByText("My_Clearance-Study.pdf")).toBeInTheDocument();
    expect(within(row("Manuscript")).getByRole("button", { name: "Download the Manuscript Template, thesis-format.docx" })).toBeInTheDocument();
    expect(within(row("Approval Sheet")).getByText("Required for review")).toBeInTheDocument();
    expect(within(row("Approval Sheet")).getByRole("button", { name: "Download the Approval Sheet Template, approval-sheet.docx" })).toBeInTheDocument();
    expect(within(row("Patent Search Report")).getByText("Optional")).toBeInTheDocument();
    expect(within(row("Patent Search Report")).queryByRole("button", { name: /Template/ })).not.toBeInTheDocument();
    expect(screen.getByText(/Only the manuscript is needed to submit/)).toBeInTheDocument();
  });

  it("shows a long RDCO description in two lines, expands it, and keeps its links clickable", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await toDocuments(user);

    const approval = within(row("Approval Sheet"));
    const description = approval.getByText(/Complete the signed approval sheet/).closest("p");
    expect(description).not.toBeNull();
    expect(description).toHaveClass("line-clamp-2");
    expect(approval.getByRole("link", { name: "https://example.edu/approval" })).toHaveAttribute("href", "https://example.edu/approval");
    const more = approval.getByRole("button", { name: "More" });
    await user.click(more);
    expect(more).toHaveAttribute("aria-expanded", "true");
    expect(description).not.toHaveClass("line-clamp-2");
    expect(approval.getByRole("button", { name: "Less" })).toBeInTheDocument();
  });

  it("shows a short manuscript description and no extra content for an empty description", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await toDocuments(user);

    expect(within(row("Manuscript")).getByText("Upload the complete manuscript as a PDF.")).toBeInTheDocument();
    expect(within(row("Patent Search Report")).queryByText(/description/i)).not.toBeInTheDocument();
    expect(within(row("Patent Search Report")).queryByRole("button", { name: "More" })).not.toBeInTheDocument();
  });

  it("uploads a document into the draft's slot, and its row then shows it", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await toDocuments(user);

    dropOn("Approval Sheet", pdf("approval.pdf"));

    await waitFor(() => expect(documentsApi.upload).toHaveBeenCalledWith(42, APPROVAL, expect.any(File), expect.any(Object)));
    expect(await within(row("Approval Sheet")).findByText(/^v1 · Ada Reyes/)).toBeInTheDocument();
  });

  it("continues and submits with a Required document still missing", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await toDocuments(user);

    const next = screen.getByRole("button", { name: "Continue" });
    expect(next).toBeEnabled();
    await user.click(next);
    const submit = await screen.findByRole("button", { name: "Submit for review" });
    expect(submit).toBeEnabled();
    await user.click(submit);

    await waitFor(() => expect(recordsApi.submit).toHaveBeenCalledWith(42));
    expect(documentsApi.upload).not.toHaveBeenCalled();
  });

  it("lists the uploaded documents at Review, and Edit returns to them", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await toDocuments(user);
    dropOn("Approval Sheet", pdf("approval.pdf"));
    await within(row("Approval Sheet")).findByText(/^v1 · Ada Reyes/);
    await user.click(screen.getByRole("button", { name: "Continue" }));

    const documents = await screen.findByRole("region", { name: "Documents" });
    expect(documents).toHaveTextContent("Approval Sheet");
    expect(documents).not.toHaveTextContent("Patent Search Report");
    await user.click(within(documents).getByRole("button", { name: "Edit documents" }));
    expect(await screen.findByRole("list", { name: "Documents" })).toBeInTheDocument();
  });

  it("says None yet at Review when no other document was added", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);

    expect(screen.getByRole("region", { name: "Documents" })).toHaveTextContent("None yet");
  });

  // ADR-063 decision 5: a removed requirement leaves Publish, except for a file the draft already holds.
  it("shows a requirement RDCO removed only for the file it holds, with no Upload", async () => {
    const holding = { ...draftSlot(40, "Old Endorsement", true), hidden: true, uploads: [{ id: 601, record: 42, slot: 40, slot_name: "Old Endorsement", file: "uploads/old.pdf", version: 1, status: null, status_name: null, uploaded_by: SELF_ID, uploaded_by_name: "Ada Reyes", created_at: "2026-11-19T02:00:00Z", reviews: [], delete_refused: null }] };
    draftSlots = [...draftSlots, holding, { ...draftSlot(41, "Old Form", false), hidden: true }];
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await toDocuments(user);

    const old = row("Old Endorsement");
    expect(within(old).getByText(/^v1 · Ada Reyes/)).toBeInTheDocument();
    expect(within(old).queryByRole("button", { name: /^Upload/ })).not.toBeInTheDocument();
    expect(within(old).queryByText(/^(Required|Optional)$/)).not.toBeInTheDocument();
    expect(screen.queryByRole("group", { name: "Old Form" })).not.toBeInTheDocument();
  });

  it("links to the chosen type's Guidelines in a new tab", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await toDocuments(user);

    const link = screen.getByRole("link", { name: /What a Thesis \/ Research needs, and its Templates/ });
    expect(link).toHaveAttribute("href", "/guidelines#thesis-research");
    expect(link).toHaveAttribute("target", "_blank");
  });

  it("points out the chosen Adviser's Templates on a Proposal, and no other Adviser's", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user, /Proposal/);
    await toDocuments(user);

    const theirs = await screen.findByRole("region", { name: "Templates from your Adviser, Maria C. Santos" });
    expect(within(theirs).getByRole("button", { name: "Download Proposal format by Maria C. Santos, santos-format.docx" })).toBeInTheDocument();
    expect(within(theirs).getByRole("button", { name: "Download Budget sheet by Maria C. Santos, santos-budget.xlsx" })).toBeInTheDocument();
    expect(screen.queryByText("Lab rules")).not.toBeInTheDocument();
  });

  it("points out no Adviser's Templates on a Thesis", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await toDocuments(user);

    expect(screen.queryByRole("region", { name: /Templates from your Adviser/ })).not.toBeInTheDocument();
    expect(guidelinesApi.advisersTemplates).not.toHaveBeenCalled();
  });

  it("still continues when the documents don't load, and says so", async () => {
    vi.mocked(documentsApi.slotsForRecord).mockRejectedValueOnce({ isAxiosError: true, response: { status: 500, data: {} } });
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await fillDetails(user);
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByText("Your documents didn't load. You can still continue and submit.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(await screen.findByRole("button", { name: "Submit for review" })).toBeEnabled();
  });

  it("passes axe on the Documents step", async () => {
    const user = userEvent.setup();
    const { container } = await openNew();
    await completeManuscript(user, /Proposal/);
    await toDocuments(user);
    await screen.findByRole("region", { name: /Templates from your Adviser/ });

    await expectNoBlockingA11yViolations(container);
  });
});

describe("submitting", () => {
  it("offers Check again when likely-match lookup fails on a resumed draft", async () => {
    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail(COMPLETE) } as never);
    vi.mocked(recordsApi.duplicateMatches).mockRejectedValueOnce(new Error("offline"));
    const user = userEvent.setup();
    renderScreen(<PublishDialog />, { route: "/?publish=42" });
    const retry = await screen.findByRole("button", { name: "Check again" });
    await user.click(retry);
    await waitFor(() => expect(recordsApi.duplicateMatches).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Check again" })).not.toBeInTheDocument());
  });

  it("shows a likely match and lets a keyboard user acknowledge it without losing Review", async () => {
    const match = { id: 17, title: "Related Cebu research", url: "/records/17", action: "open_record", reason: "same_title" };
    vi.mocked(recordsApi.duplicateMatches).mockResolvedValue({ data: { exact: [], likely: [match], acknowledged: false } } as never);
    vi.mocked(recordsApi.acknowledgeDuplicates).mockResolvedValue({ data: { acknowledged: true, matches: [match] } } as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);
    expect(await screen.findByRole("heading", { name: "Likely manuscript matches" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Related Cebu research" })).toHaveAttribute("href", "/records/17");
    const acknowledge = screen.getByRole("button", { name: "Acknowledge matches" });
    acknowledge.focus();
    await user.keyboard("{Enter}");
    await waitFor(() => expect(recordsApi.acknowledgeDuplicates).toHaveBeenCalledWith(42, [17]));
    expect(screen.getByRole("button", { name: "Matches acknowledged" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Submit for review" })).toBeInTheDocument();
  });

  it("asks no consent at submit and sends no consent flag (ADR-054, IR-791)", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);

    expect(screen.queryByRole("checkbox", { name: /I have read/i })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Submit for review" }));

    await waitFor(() => expect(recordsApi.submit).toHaveBeenCalledWith(42));
  });

  it("keeps step 3 on a 400 and shows the field errors", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.submit).mockRejectedValueOnce({
      response: {
        status: 400,
        data: { detail: "This record can't be submitted yet.", title: ["A record with this title already exists."] },
      },
    });
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);

    await user.click(screen.getByRole("button", { name: "Submit for review" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("This record can't be submitted yet.");
    expect(alert).toHaveTextContent("Title: A record with this title already exists.");
    expect(screen.getByRole("heading", { name: "Manuscript" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Submit for review" })).toBeInTheDocument();
  });
});

describe("a network failure", () => {
  it("on submit offers Try again, and trying again submits", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.submit)
      .mockRejectedValueOnce(new Error("Network Error"))
      .mockResolvedValueOnce({ data: { detail: "Submitted." } } as never);
    vi.mocked(recordsApi.detail).mockResolvedValue({
      data: draftDetail({ pipeline_status: "in_review", current_holders: [] }),
    } as never);
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);
    await user.click(screen.getByRole("button", { name: "Submit for review" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/couldn't reach IRIS/);
    await user.click(screen.getByRole("button", { name: "Try again" }));

    expect(await screen.findByRole("heading", { name: "Submitted for review" })).toBeInTheDocument();
    expect(recordsApi.submit).toHaveBeenCalledTimes(2);
  });
});

describe("success", () => {
  it("passes axe", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.detail).mockResolvedValue({
      data: draftDetail({
        pipeline_status: "in_review",
        current_holders: [{ party: "intake", label: "Intake", opened_at: null, opened_by: null }],
      }),
    } as never);
    const { container } = await openNew();
    await completeManuscript(user);
    await completeDetails(user);
    await user.click(screen.getByRole("button", { name: "Submit for review" }));
    await screen.findByRole("heading", { name: "Submitted for review" });

    await expectNoBlockingA11yViolations(container);
  });

  // Rule change, 2026-10-06 (lead): Intake is retired (ADR-032 invariant 1)
  // and is never named, though the server reports it until IR-260.
  it("never names Intake, though the server reports it", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.detail).mockResolvedValue({
      data: draftDetail({
        pipeline_status: "in_review",
        current_holders: [{ party: "intake", label: "Intake", opened_at: null, opened_by: null }],
      }),
    } as never);
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);
    await user.click(screen.getByRole("button", { name: "Submit for review" }));

    expect(await screen.findByRole("heading", { name: "Submitted for review" })).toBeInTheDocument();
    expect(screen.queryByText(/Intake/)).not.toBeInTheDocument();
    expect(screen.queryByText(/your adviser reads it/i)).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open paper" })).toHaveAttribute("href", "/records/42");
    expect(screen.getByRole("button", { name: "Publish another" })).toBeInTheDocument();
    // Announced politely, so a screen reader hears the outcome without moving focus.
    const announced = screen.getAllByRole("status").map((region) => region.textContent).join(" ");
    expect(announced).toMatch(/Submitted for review\./);
    expect(announced).not.toMatch(/Intake/);
  });

  it("names the adviser when the server says the adviser holds it", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.detail).mockResolvedValue({
      data: draftDetail({
        pipeline_status: "in_review",
        adviser: 21,
        current_holders: [{ party: "adviser", label: "Adviser", opened_at: null, opened_by: null }],
      }),
    } as never);
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);
    await user.click(screen.getByRole("button", { name: "Submit for review" }));

    expect(await screen.findByRole("heading", { name: "Sent to Maria C. Santos for review" })).toBeInTheDocument();
  });

  it("starts over on Publish another", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.detail).mockResolvedValue({
      data: draftDetail({ pipeline_status: "in_review", current_holders: [] }),
    } as never);
    await openNew();
    await completeManuscript(user);
    await completeDetails(user);
    await user.click(screen.getByRole("button", { name: "Submit for review" }));
    await user.click(await screen.findByRole("button", { name: "Publish another" }));

    // From nothing: back at the manuscript step, with no type chosen.
    expect(await screen.findByRole("radio", { name: /Proposal/ })).not.toBeChecked();
    expect(screen.getByRole("button", { name: "Continue" })).toBeEnabled();
    expect(screen.queryByText("Choose what you're publishing.")).not.toBeInTheDocument();
  });
});

describe("resuming a draft from /?publish=<id>", () => {
  it("opens at Details when the manuscript is there but the details are not", async () => {
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    expect(await screen.findByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ })).toHaveValue("My Clearance Study");
    expect(recordsApi.detail).toHaveBeenCalledWith(42);
    expect(recordsApi.create).not.toHaveBeenCalled();
  });

  it("opens at the review when everything is filled in", async () => {
    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail(COMPLETE) } as never);
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    expect(await screen.findByRole("heading", { name: "Manuscript" })).toBeInTheDocument();
    expect(screen.getByText("Maria C. Santos")).toBeInTheDocument();
  });

  it("opens at the manuscript when no file was uploaded", async () => {
    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail({ abstract_file: null }) } as never);
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    const user = userEvent.setup();
    expect(await screen.findByRole("radio", { name: /Thesis \/ Research/ })).toBeChecked();
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(screen.getByText("Upload your manuscript as a PDF to continue.")).toBeInTheDocument();
    expect(screen.queryByText("Choose what you're publishing.")).not.toBeInTheDocument();
  });

  it("does not erase a saved field of research when that list failed to load", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.classifications).mockRejectedValue(new Error("Network Error"));
    vi.mocked(recordsApi.detail).mockResolvedValue({
      data: draftDetail({ ...COMPLETE, abstract: "", classification: "Computing" }),
    } as never);
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    await user.type(await screen.findByRole("textbox", { name: /^(Abstract|Proposal summary|Project summary)/ }), COMPLETE.abstract);
    await user.click(screen.getByRole("button", { name: "Continue" }));
    await screen.findByRole("heading", { name: "Manuscript" });

    const calls = vi.mocked(recordsApi.update).mock.calls;
    const payload = calls[calls.length - 1][1];
    expect(payload).not.toHaveProperty("classification");
    expect(payload).toHaveProperty("psced", null);
  });

  it("says so when the record has already been submitted", async () => {
    vi.mocked(recordsApi.detail).mockResolvedValue({
      data: draftDetail({ pipeline_status: "in_review" }),
    } as never);
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    expect(await screen.findByText(/already been submitted/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open paper" })).toHaveAttribute("href", "/records/42");
  });

  it("says so when the draft cannot be found", async () => {
    vi.mocked(recordsApi.detail).mockRejectedValue({ response: { status: 404, data: { detail: "Not found." } } });
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    expect(await screen.findByText(/couldn't find that draft/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Start a new submission" })).toBeInTheDocument();
  });
});

describe("closing", () => {
  it("asks first while an upload is in flight", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.uploadManuscript).mockReturnValue(new Promise(() => {}) as never);
    await openNew();

    await chooseType(user, /Thesis \/ Research/);
    dropFile(pdf());
    await screen.findByRole("progressbar");
    await user.click(screen.getByRole("button", { name: "Close" }));

    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByRole("alertdialog", { name: "Stop the upload and close?" })).toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole("button", { name: "Keep uploading" })).toHaveFocus());
    await user.click(screen.getByRole("button", { name: "Keep uploading" }));
    expect(screen.queryByText(/Stop the upload and close/)).not.toBeInTheDocument();
  });

  it("closes at once when nothing was entered", async () => {
    const user = userEvent.setup();
    await openNew();
    await screen.findByRole("radio", { name: /Proposal/ });

    await user.click(screen.getByRole("button", { name: "Close" }));

    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });

  // IR-1227 (ADR-009 decision 6): closing asks what to do with the work.
  describe("with a draft saved", () => {
    async function closeDraft() {
      const user = userEvent.setup();
      renderScreen(<PublishDialog />, { route: "/?publish=42" });
      await screen.findByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
      await user.click(screen.getByRole("button", { name: "Close" }));
      return user;
    }

    it("asks whether to leave it, keeping it as a draft by default", async () => {
      await closeDraft();

      const question = screen.getByRole("alertdialog", { name: "Leave this submission?" });
      expect(question).toHaveAccessibleDescription(
        "Your answers are saved as a draft. You can finish it later from My submissions.",
      );
      await waitFor(() => expect(within(question).getByRole("button", { name: "Keep as draft" })).toHaveFocus());
      expect(within(question).getByRole("button", { name: "Delete draft" })).toBeInTheDocument();
      expect(within(question).getByRole("button", { name: "Keep editing" })).toBeInTheDocument();
    });

    it("asks in its own popup over the form, and steps aside while the deletion is confirmed", async () => {
      const user = await closeDraft();

      const question = screen.getByRole("alertdialog", { name: "Leave this submission?" });
      expect(screen.getByRole("dialog", { name: "Publish your research" })).not.toContainElement(question);

      await user.click(screen.getByRole("button", { name: "Delete draft" }));
      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();

      await user.click(within(screen.getByRole("dialog", { name: "Delete this draft?" })).getByRole("button", { name: "Cancel" }));
      const back = screen.getByRole("alertdialog", { name: "Leave this submission?" });
      await waitFor(() => expect(within(back).getByRole("button", { name: "Keep as draft" })).toHaveFocus());
    });

    it("keeps editing when the popup is dismissed with Escape", async () => {
      const user = await closeDraft();

      await user.keyboard("{Escape}");

      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
      expect(screen.getByRole("dialog", { name: "Publish your research" })).toBeInTheDocument();
      expect(recordsApi.delete).not.toHaveBeenCalled();
    });

    it("leaves the reader on the page it opened over, query and all (IR-1258)", async () => {
      const user = userEvent.setup();
      renderScreen(<><PublishDialog /><Address /></>, { route: "/records/mine?section=research&publish=42" });
      await screen.findByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
      await user.click(screen.getByRole("button", { name: "Close" }));
      await user.click(screen.getByRole("button", { name: "Keep as draft" }));

      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
      expect(screen.getByRole("status", { name: "Address" })).toHaveTextContent(/^\/records\/mine\?section=research$/);
    });

    it("closes and keeps the draft on Keep as draft", async () => {
      const user = await closeDraft();

      await user.click(screen.getByRole("button", { name: "Keep as draft" }));

      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
      expect(recordsApi.delete).not.toHaveBeenCalled();
    });

    it("goes back to the form on Keep editing", async () => {
      const user = await closeDraft();

      await user.click(screen.getByRole("button", { name: "Keep editing" }));

      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
      expect(screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ })).toBeInTheDocument();
    });

    // IR-1256: asked in a dialog over the form, as My Library asks, rather than inline.
    it("asks over the form, deletes only once confirmed, then closes", async () => {
      vi.mocked(recordsApi.delete).mockResolvedValue({ status: 204 } as never);
      const user = await closeDraft();

      await user.click(screen.getByRole("button", { name: "Delete draft" }));
      const confirm = screen.getByRole("dialog", { name: "Delete this draft?" });
      expect(confirm).toHaveTextContent("and its files will be removed. It can't be restored.");
      expect(screen.getByRole("dialog", { name: "Publish your research" })).not.toContainElement(confirm);
      await waitFor(() => expect(within(confirm).getByRole("button", { name: "Cancel" })).toHaveFocus());
      expect(recordsApi.delete).not.toHaveBeenCalled();
      await user.click(within(confirm).getByRole("button", { name: "Delete draft" }));

      expect(recordsApi.delete).toHaveBeenCalledWith(42);
      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    });

    it("keeps the draft when the deletion is cancelled, back at the leave question", async () => {
      const user = await closeDraft();

      await user.click(screen.getByRole("button", { name: "Delete draft" }));
      await user.click(within(screen.getByRole("dialog", { name: "Delete this draft?" })).getByRole("button", { name: "Cancel" }));

      expect(recordsApi.delete).not.toHaveBeenCalled();
      expect(screen.queryByRole("dialog", { name: "Delete this draft?" })).not.toBeInTheDocument();
      expect(screen.getByRole("alertdialog", { name: "Leave this submission?" })).toBeInTheDocument();
    });

    it("closes only the question on Escape, leaving the form open", async () => {
      const user = await closeDraft();

      await user.click(screen.getByRole("button", { name: "Delete draft" }));
      await user.keyboard("{Escape}");

      expect(screen.queryByRole("dialog", { name: "Delete this draft?" })).not.toBeInTheDocument();
      expect(screen.getByRole("dialog", { name: "Publish your research" })).toBeInTheDocument();
      expect(recordsApi.delete).not.toHaveBeenCalled();
    });

    it("stays open and says so when the deletion fails", async () => {
      vi.mocked(recordsApi.delete).mockRejectedValue({ response: { status: 500 } });
      const user = await closeDraft();

      await user.click(screen.getByRole("button", { name: "Delete draft" }));
      const confirm = screen.getByRole("dialog", { name: "Delete this draft?" });
      await user.click(within(confirm).getByRole("button", { name: "Delete draft" }));

      expect(await within(confirm).findByRole("alert")).not.toBeEmptyDOMElement();
      expect(screen.getByRole("dialog", { name: "Publish your research" })).toBeInTheDocument();
    });
  });

  describe("with entries but no manuscript yet", () => {
    async function closeUnsaved() {
      const user = userEvent.setup();
      await openNew();
      await chooseType(user, /Thesis \/ Research/);
      await user.click(screen.getByRole("button", { name: "Close" }));
      return user;
    }

    it("asks whether to discard them", async () => {
      await closeUnsaved();

      const question = screen.getByRole("alertdialog", { name: "Discard what you've entered?" });
      await waitFor(() => expect(within(question).getByRole("button", { name: "Keep editing" })).toHaveFocus());
      expect(within(question).getByRole("button", { name: "Discard" })).toBeInTheDocument();
    });

    it("closes on Discard, with nothing saved or deleted", async () => {
      const user = await closeUnsaved();

      await user.click(screen.getByRole("button", { name: "Discard" }));

      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
      expect(recordsApi.create).not.toHaveBeenCalled();
      expect(recordsApi.delete).not.toHaveBeenCalled();
    });

    it("goes back to the form on Keep editing", async () => {
      const user = await closeUnsaved();

      await user.click(screen.getByRole("button", { name: "Keep editing" }));

      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
      expect(screen.getByRole("radio", { name: /Thesis \/ Research/ })).toBeChecked();
    });
  });
});

// IR-1312: every way out of Publish asks, not only Close.
describe("leaving by Back, another page, reload or Keep as draft (IR-1312)", () => {
  let navigateTo: NavigateFunction;
  /** The router's own navigate, as Back/Forward or a link elsewhere would use it. */
  function Navigator() {
    navigateTo = useNavigate();
    return null;
  }
  const address = () => screen.getByRole("status", { name: "Address" });
  const back = () => act(() => { void navigateTo(-1); });

  /** Opened from My Library, so Back has somewhere to go. */
  async function openFromLibrary(target: string) {
    renderScreen(<><Navigator /><PublishDialog /><Address /></>, { route: "/records/mine" });
    act(() => { void navigateTo(`/records/mine?publish=${target}`); });
    await screen.findByRole("dialog", { name: "Publish your research" });
  }

  async function openDraftFromLibrary() {
    await openFromLibrary("42");
    await screen.findByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
  }

  /** Whether the browser would warn before a reload or tab close. */
  function reloadWarns() {
    const event = new Event("beforeunload", { cancelable: true });
    window.dispatchEvent(event);
    return event.defaultPrevented;
  }

  it("asks before Back leaves a draft; Keep editing stays, Keep as draft goes", async () => {
    const user = userEvent.setup();
    await openDraftFromLibrary();

    back();
    const question = await screen.findByRole("alertdialog", { name: "Leave this submission?" });
    await user.click(within(question).getByRole("button", { name: "Keep editing" }));
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(screen.getByRole("dialog", { name: "Publish your research" })).toBeInTheDocument();
    expect(address()).toHaveTextContent("/records/mine?publish=42");

    back();
    await user.click(await screen.findByRole("button", { name: "Keep as draft" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(address()).toHaveTextContent(/^\/records\/mine$/);
    expect(recordsApi.delete).not.toHaveBeenCalled();
  });

  it("asks before a navigation elsewhere drops ?publish=, and goes there once answered", async () => {
    const user = userEvent.setup();
    await openDraftFromLibrary();

    act(() => { void navigateTo("/discover"); });
    await user.click(await screen.findByRole("button", { name: "Keep as draft" }));

    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(address()).toHaveTextContent(/^\/discover$/);
  });

  it("asks to discard a type chosen with no manuscript when Back is pressed", async () => {
    const user = userEvent.setup();
    await openFromLibrary("new");
    await chooseType(user, /Thesis \/ Research/);

    back();
    const question = await screen.findByRole("alertdialog", { name: "Discard what you've entered?" });
    await user.click(within(question).getByRole("button", { name: "Discard" }));

    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(address()).toHaveTextContent(/^\/records\/mine$/);
    expect(recordsApi.create).not.toHaveBeenCalled();
  });

  it("asks to stop an upload in flight when Back is pressed, and Stop aborts it", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.uploadManuscript).mockReturnValue(new Promise(() => {}) as never);
    await openFromLibrary("new");
    await chooseType(user, /Thesis \/ Research/);
    dropFile(pdf());
    await screen.findByRole("progressbar");

    back();
    await user.click(await screen.findByRole("button", { name: "Stop and close" }));

    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    const options = vi.mocked(recordsApi.uploadManuscript).mock.calls[0][2] as { signal: AbortSignal };
    expect(options.signal.aborted).toBe(true);
    expect(address()).toHaveTextContent(/^\/records\/mine$/);
  });

  it("leaves on Back with no question when nothing was entered", async () => {
    await openFromLibrary("new");
    await screen.findByRole("radio", { name: /Proposal/ });

    back();

    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(address()).toHaveTextContent(/^\/records\/mine$/);
  });

  it("asks once when Close is used, never a second time for its own navigation", async () => {
    const user = userEvent.setup();
    await openFromLibrary("new");
    await chooseType(user, /Thesis \/ Research/);

    await user.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.getAllByRole("alertdialog")).toHaveLength(1);
    await user.click(screen.getByRole("button", { name: "Discard" }));

    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(address()).toHaveTextContent(/^\/records\/mine$/);
  });

  it("warns before a reload only while something would be lost", async () => {
    const user = userEvent.setup();
    let finishUpload: () => void = () => {};
    vi.mocked(recordsApi.uploadManuscript).mockReturnValue(
      new Promise<void>((resolve) => { finishUpload = resolve; }) as never,
    );
    await openNew();
    expect(reloadWarns()).toBe(false);

    await chooseType(user, /Thesis \/ Research/);
    expect(reloadWarns()).toBe(true);

    dropFile(pdf());
    await screen.findByRole("progressbar");
    expect(reloadWarns()).toBe(true);

    act(() => finishUpload());
    await screen.findByText(/uploaded/i, { selector: "p" });
    expect(reloadWarns()).toBe(false);
  });

  it("warns before a reload while Details has unsaved edits, and not once they are saved", async () => {
    vi.mocked(recordsApi.update).mockResolvedValue({ data: { id: 42, details_revision: 4 } } as never);
    const user = userEvent.setup();
    await openDraftFromLibrary();
    expect(reloadWarns()).toBe(false);

    await user.type(screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ }), " Revised");
    expect(reloadWarns()).toBe(true);

    expect(await screen.findByText("All changes saved.", {}, { timeout: 4000 })).toBeInTheDocument();
    expect(reloadWarns()).toBe(false);
  });

  describe("Keep as draft saves first", () => {
    const titleField = () => screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });

    async function editThenKeep(user: ReturnType<typeof userEvent.setup>, title: string) {
      await openDraftFromLibrary();
      await user.clear(titleField());
      await user.type(titleField(), title);
      await user.click(screen.getByRole("button", { name: "Close" }));
      await user.click(screen.getByRole("button", { name: "Keep as draft" }));
    }

    it("saves an edit still waiting for the pause, then closes", async () => {
      vi.mocked(recordsApi.update).mockResolvedValue({ data: { id: 42, details_revision: 4 } } as never);
      const user = userEvent.setup();
      await editThenKeep(user, "A Title Typed Just Now");

      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
      expect(recordsApi.update).toHaveBeenCalledTimes(1);
      expect(vi.mocked(recordsApi.update).mock.calls[0][1]).toMatchObject({ title: "A Title Typed Just Now" });
    });

    it("closes a new draft whose untouched fields can't be saved yet, without warning about them", async () => {
      vi.mocked(recordsApi.update).mockResolvedValue({ data: { id: 42, details_revision: 4 } } as never);
      const user = userEvent.setup();
      await openFromLibrary("new");
      await completeManuscript(user);
      // The abstract and adviser are empty and never reach the server, but the author has not touched them.
      expect(reloadWarns()).toBe(false);

      await user.clear(titleField());
      await user.type(titleField(), "A Title For A New Draft");
      expect(reloadWarns()).toBe(true);
      await user.click(screen.getByRole("button", { name: "Close" }));
      await user.click(screen.getByRole("button", { name: "Keep as draft" }));

      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
      expect(vi.mocked(recordsApi.update).mock.calls.at(-1)?.[1]).toMatchObject({ title: "A Title For A New Draft" });
    });

    it("stays open when the save fails, says so, and Try again saves and closes", async () => {
      vi.mocked(recordsApi.update)
        .mockRejectedValueOnce({ response: { status: 503, data: {} } })
        .mockResolvedValue({ data: { id: 42, details_revision: 4 } } as never);
      const user = userEvent.setup();
      await editThenKeep(user, "A Title Typed Just Now");

      const question = await screen.findByRole("alertdialog", { name: "Leave this submission?" });
      await waitFor(() => expect(question).toHaveAccessibleDescription("Your latest changes weren't saved."));
      expect(screen.getByRole("dialog", { name: "Publish your research" })).toBeInTheDocument();
      expect(within(question).getByRole("button", { name: "Leave without saving" })).toBeInTheDocument();

      await user.click(within(question).getByRole("button", { name: "Try again" }));
      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
      expect(recordsApi.update).toHaveBeenCalledTimes(2);
    });

    it("leaves without saving when the author chooses to", async () => {
      vi.mocked(recordsApi.update).mockRejectedValue({ response: { status: 503, data: {} } });
      const user = userEvent.setup();
      await editThenKeep(user, "A Title Typed Just Now");

      await user.click(await screen.findByRole("button", { name: "Leave without saving" }));

      await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
      expect(address()).toHaveTextContent(/^\/records\/mine$/);
    });

    it("says when an answer can't be saved until Continue, and Keep editing stays", async () => {
      vi.mocked(recordsApi.update).mockResolvedValue({ data: { id: 42, details_revision: 4 } } as never);
      const user = userEvent.setup();
      await editThenKeep(user, "Abc");

      const question = await screen.findByRole("alertdialog", { name: "Leave this submission?" });
      await waitFor(() => expect(question).toHaveAccessibleDescription(
        "Some answers aren't saved yet: Continue saves them, or shows what needs fixing.",
      ));
      expect(within(question).getByRole("button", { name: "Leave without them" })).toBeInTheDocument();
      await user.click(within(question).getByRole("button", { name: "Keep editing" }));

      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
      expect(titleField()).toHaveValue("Abc");
    });
  });
});

describe("autofill from the manuscript (IR-833; supersedes IR-409's chips)", () => {
  // IR-409 only offered title and abstract as chips and stopped asking after
  // 90 s. IR-833 fills a reliable title and abstract in, with Undo, offers
  // labelled authors, keywords and publication year, and keeps asking with a
  // backoff that ends in Check again. Every author decision survives.
  const FOUND_TITLE = "Clearance-Aware Resubmission in a University Research Office";
  const FOUND_ABSTRACT = "This study examines how a research office can preserve clearances across revisions.";
  const NEUTRAL = "We couldn't read details from this file — fill them in below.";

  const titleField = () => screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
  const abstractField = () => screen.getByRole("textbox", { name: /^(Abstract|Proposal summary|Project summary)/ });
  const chip = (field: string) => screen.queryByRole("group", { name: `Suggested ${field}` });
  const filled = (field: string) => screen.queryByRole("group", { name: `Filled in ${field}` });

  function entry<T>(value: T, more: Record<string, unknown> = {}) {
    return { value, basis: "labelled_front_matter", page: null, region: null, auto_apply: false, exceeds_limit: false, ...more };
  }

  /** A reply in IR-833's contract. */
  function reading(
    found: Record<string, unknown> = {},
    { state = "ready", revision = "rev-a", phase, retryable = false }: { state?: string; revision?: string; phase?: string; retryable?: boolean } = {},
  ) {
    const fields = { title: null, abstract: null, authors: null, keywords: null, publication_year: null, ...found } as Record<string, { value: unknown } | null>;
    return {
      data: {
        state,
        suggestions: { title: (fields.title?.value as string) ?? null, abstract: (fields.abstract?.value as string) ?? null },
        fields: state === "ready" ? fields : { title: null, abstract: null, authors: null, keywords: null, publication_year: null },
        source: "pdf_structure",
        manuscript_revision: revision,
        phase: phase ?? (state === "ready" ? "ready" : state === "pending" ? "reading" : state),
        retryable,
        message: null,
      },
    };
  }

  const TITLE = entry(FOUND_TITLE, { basis: "document_title", auto_apply: true, page: 1 });
  const ABSTRACT = entry(FOUND_ABSTRACT, { basis: "abstract_section", auto_apply: true, page: 2 });

  it("fills an empty abstract and the title made from the file name, and says where each came from", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({ title: TITLE, abstract: ABSTRACT }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    await waitFor(() => expect(titleField()).toHaveValue(FOUND_TITLE));
    expect(abstractField()).toHaveValue(FOUND_ABSTRACT);
    expect(within(filled("title")!).getByText("Found on page 1")).toBeInTheDocument();
    expect(within(filled("abstract")!).getByText("Found on page 2")).toBeInTheDocument();
    expect(chip("title")).not.toBeInTheDocument();
    expect(await screen.findByText(
      "Filled in the title and abstract from your PDF. You can undo this under each field.",
      { selector: "[role=status]" },
    )).toBeInTheDocument();
  });

  it("puts the previous values back on Undo and does not fill them in again", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({ title: TITLE, abstract: ABSTRACT }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await waitFor(() => expect(titleField()).toHaveValue(FOUND_TITLE));

    await user.click(within(filled("title")!).getByRole("button", { name: "Undo" }));
    await user.click(within(filled("abstract")!).getByRole("button", { name: "Undo" }));

    expect(titleField()).toHaveValue("My Clearance Study");
    expect(abstractField()).toHaveValue("");
    expect(abstractField()).toHaveFocus();
    // Leaving and coming back reads the PDF again; a dismissed value stays out.
    await user.click(screen.getByRole("button", { name: "Back" }));
    await user.click(screen.getByRole("button", { name: "Continue" }));
    await waitFor(() => expect(recordsApi.metadataSuggestions).toHaveBeenCalledTimes(2));
    expect(titleField()).toHaveValue("My Clearance Study");
    expect(abstractField()).toHaveValue("");
    expect(chip("title")).not.toBeInTheDocument();
  });

  it("keeps what the author typed while the PDF was read, and offers Replace with suggestion", async () => {
    vi.mocked(recordsApi.metadataSuggestions)
      .mockResolvedValueOnce(reading({}, { state: "pending" }) as never)
      .mockResolvedValue(reading({ abstract: ABSTRACT }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await screen.findAllByText("Reading your PDF…");

    await user.type(abstractField(), "My own words about this study.");
    const offer = await screen.findByRole("group", { name: "Suggested abstract" }, { timeout: 4000 });

    expect(abstractField()).toHaveValue("My own words about this study.");
    await user.click(within(offer).getByRole("button", { name: "Replace with suggestion" }));
    expect(abstractField()).toHaveValue(FOUND_ABSTRACT);
  });

  it("keeps a field the author cleared while the PDF was read", async () => {
    vi.mocked(recordsApi.metadataSuggestions)
      .mockResolvedValueOnce(reading({}, { state: "pending" }) as never)
      .mockResolvedValue(reading({ title: TITLE }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await screen.findAllByText("Reading your PDF…");

    await user.clear(titleField());
    await screen.findByRole("group", { name: "Suggested title" }, { timeout: 4000 });

    expect(titleField()).toHaveValue("");
  });

  it("does not offer a value back once it was filled in and then edited", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({ abstract: ABSTRACT }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await waitFor(() => expect(abstractField()).toHaveValue(FOUND_ABSTRACT));

    await user.type(abstractField(), " Plus a sentence of mine.");

    expect(chip("abstract")).not.toBeInTheDocument();
    expect(filled("abstract")).not.toBeInTheDocument();
    expect(abstractField()).toHaveValue(`${FOUND_ABSTRACT} Plus a sentence of mine.`);
  });

  it("offers labelled authors, keywords and publication year, and fills each only when accepted", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({
      authors: entry(["Juan dela Cruz", "Maria Santos"]),
      keywords: entry(["irrigation", "solar pumps"], { page: 1 }),
      publication_year: entry(2024),
    }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    const authors = await screen.findByRole("group", { name: "Suggested authors" });
    expect(screen.getByRole("list", { name: "Authors added" })).toHaveTextContent("Ada Reyes");
    expect(screen.getByRole("textbox", { name: "Keywords" })).toHaveValue("");
    expect(screen.getByRole("spinbutton", { name: "Publication year" })).toHaveValue(null);
    expect(within(chip("keywords")!).getByText("Found on page 1")).toBeInTheDocument();

    // The signed-in author is the default; replacing them is spelled out.
    await user.click(within(authors).getByRole("button", { name: "Replace with suggestion" }));
    await user.click(within(chip("keywords")!).getByRole("button", { name: "Use" }));
    await user.click(within(chip("publication year")!).getByRole("button", { name: "Use" }));

    const added = screen.getByRole("list", { name: "Authors added" });
    expect(within(added).getAllByRole("listitem").map((li) => li.textContent)).toEqual(["Juan dela Cruz", "Maria Santos"]);
    expect(screen.getByRole("textbox", { name: "Keywords" })).toHaveValue("irrigation, solar pumps");
    expect(screen.getByRole("spinbutton", { name: "Publication year" })).toHaveValue(2024);
    // A publication year is not a completion year.
    expect(screen.getByRole("spinbutton", { name: /Year \(completed\)/ })).toHaveValue(new Date().getFullYear());
  });

  it("removes an offer on Dismiss and leaves the field alone", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({ keywords: entry(["irrigation"]) }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    await user.click(within(await screen.findByRole("group", { name: "Suggested keywords" })).getByRole("button", { name: "Dismiss" }));

    expect(chip("keywords")).not.toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Keywords" })).toHaveValue("");
  });

  it("offers an overlong abstract for review rather than filling it in or cutting it", async () => {
    const long = "word ".repeat(1100).trim();
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({
      abstract: entry(long, { basis: "abstract_section", auto_apply: false, exceeds_limit: true }),
    }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    const offer = await screen.findByRole("group", { name: "Suggested abstract" });
    expect(within(offer).getByText("This is longer than the field allows. Shorten it after using it.")).toBeInTheDocument();
    expect(abstractField()).toHaveValue("");
  });

  it("treats a resumed draft's saved title as the author's when no decision was saved", async () => {
    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail({ title: "A Title I Wrote" }) } as never);
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({ title: TITLE }) as never);
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    const offer = await screen.findByRole("group", { name: "Suggested title" });
    expect(within(offer).getByRole("button", { name: "Replace with suggestion" })).toBeInTheDocument();
    expect(titleField()).toHaveValue("A Title I Wrote");
  });

  it("restores saved decisions on reopening: a filled title keeps its Undo, a typed abstract stays the author's", async () => {
    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail({
      title: FOUND_TITLE,
      abstract: "Words the author wrote last week, long enough to count.",
      metadata_sources: {
        title: { state: "automatic", source_revision: "rev-a", previous: "My Clearance Study" },
        abstract: { state: "authored" },
      },
    }) } as never);
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({ title: TITLE, abstract: ABSTRACT }) as never);
    const user = userEvent.setup();
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    const note = await screen.findByRole("group", { name: "Filled in title" });
    expect(abstractField()).toHaveValue("Words the author wrote last week, long enough to count.");
    expect(within(screen.getByRole("group", { name: "Suggested abstract" })).getByRole("button", { name: "Replace with suggestion" })).toBeInTheDocument();

    await user.click(within(note).getByRole("button", { name: "Undo" }));
    expect(titleField()).toHaveValue("My Clearance Study");
  });

  it("lets a reopened placeholder title be filled in", async () => {
    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail({ metadata_sources: { title: { state: "placeholder" } } }) } as never);
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({ title: TITLE }) as never);
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    await screen.findByRole("group", { name: "Filled in title" });
    expect(titleField()).toHaveValue(FOUND_TITLE);
  });

  it("shows Reading your PDF… while pending, without disabling the fields", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({}, { state: "pending" }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    expect(await screen.findAllByText("Reading your PDF…")).not.toHaveLength(0);
    expect(titleField()).toBeEnabled();
    expect(abstractField()).toBeEnabled();
    await user.type(abstractField(), "Typed while it reads.");
    expect(abstractField()).toHaveValue("Typed while it reads.");
  });

  it("says when the read is being retried", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({}, { state: "pending", phase: "retrying" }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    expect(await screen.findAllByText("Reading your PDF didn't work the first time. Trying again…")).not.toHaveLength(0);
  });

  it("stops asking once the author leaves Details", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({}, { state: "pending" }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await screen.findAllByText("Reading your PDF…");
    const asked = vi.mocked(recordsApi.metadataSuggestions).mock.calls.length;

    await user.click(screen.getByRole("button", { name: "Back" }));
    // Longer than the first 2 s interval: a poll still running would have fired.
    await new Promise((resolve) => setTimeout(resolve, 2500));

    expect(recordsApi.metadataSuggestions).toHaveBeenCalledTimes(asked);
  });

  it("says Still processing when its time is up, and Check again asks afresh", async () => {
    const start = Date.now();
    const clock = vi.spyOn(Date, "now");
    vi.mocked(recordsApi.metadataSuggestions)
      .mockImplementationOnce(async () => {
        // Two minutes pass while the first answer is on its way.
        clock.mockReturnValue(start + 121_000);
        return reading({}, { state: "pending" }) as never;
      })
      .mockResolvedValue(reading({ title: TITLE }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    expect(await screen.findByText(/Still processing your PDF/, { selector: "p" })).toBeInTheDocument();
    clock.mockRestore();
    await user.click(screen.getByRole("button", { name: "Check again" }));

    await waitFor(() => expect(titleField()).toHaveValue(FOUND_TITLE));
    expect(screen.queryByText(/Still processing your PDF/, { selector: "p" })).not.toBeInTheDocument();
  });

  it.each(["failed", "unsupported"])("shows the neutral line, not an error, on %s", async (state) => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({}, { state }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    expect(await screen.findByText(NEUTRAL)).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.queryByText("Reading your PDF…")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Retry extraction" })).not.toBeInTheDocument();
  });

  it("offers Retry extraction after a final failure, and reads again", async () => {
    vi.mocked(recordsApi.metadataSuggestions)
      .mockResolvedValueOnce(reading({}, { state: "failed", retryable: true }) as never)
      .mockResolvedValue(reading({ title: TITLE }) as never);
    vi.mocked(recordsApi.retryExtraction).mockResolvedValue(reading({}, { state: "pending" }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    await user.click(await screen.findByRole("button", { name: "Retry extraction" }));

    expect(recordsApi.retryExtraction).toHaveBeenCalledWith(42, "rev-a");
    await waitFor(() => expect(titleField()).toHaveValue(FOUND_TITLE));
  });

  it("says when the PDF was read but held nothing to fill in", async () => {
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);

    expect(await screen.findByText("We read your PDF but found no details to fill in.")).toBeInTheDocument();
    expect(screen.queryByText(NEUTRAL)).not.toBeInTheDocument();
  });

  it("asks again when Details is re-entered after failed", async () => {
    vi.mocked(recordsApi.metadataSuggestions)
      .mockResolvedValueOnce(reading({}, { state: "failed" }) as never)
      .mockResolvedValue(reading({ keywords: entry(["irrigation"]) }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await screen.findByText(NEUTRAL);

    await user.click(screen.getByRole("button", { name: "Back" }));
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByRole("group", { name: "Suggested keywords" })).toBeInTheDocument();
    expect(screen.queryByText(NEUTRAL)).not.toBeInTheDocument();
  });

  async function replaceManuscript(user: ReturnType<typeof userEvent.setup>) {
    await user.click(screen.getByRole("button", { name: "Back" }));
    await user.click(screen.getByRole("button", { name: "Replace file" }));
    dropFile(pdf("Second_Draft.pdf"));
    await waitFor(() => expect(recordsApi.uploadManuscript).toHaveBeenCalledTimes(2));
  }

  it("replaces an untouched filled-in value with the new file's, and keeps what the author typed", async () => {
    vi.mocked(recordsApi.metadataSuggestions)
      .mockResolvedValueOnce(reading({ title: entry("The Old File's Title", { auto_apply: true }) }) as never)
      .mockResolvedValue(reading({ title: TITLE, abstract: ABSTRACT }, { revision: "rev-b" }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await waitFor(() => expect(titleField()).toHaveValue("The Old File's Title"));
    await user.type(abstractField(), "Typed against the old file, long enough to count.");

    await replaceManuscript(user);
    await screen.findByText(/uploaded/i, { selector: "p" });
    await user.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() => expect(titleField()).toHaveValue(FOUND_TITLE));
    expect(abstractField()).toHaveValue("Typed against the old file, long enough to count.");
    expect(screen.queryByText("The Old File's Title")).not.toBeInTheDocument();
  });

  it("marks a filled-in value the new file does not have, rather than dropping it", async () => {
    vi.mocked(recordsApi.metadataSuggestions)
      .mockResolvedValueOnce(reading({ title: TITLE }) as never)
      .mockResolvedValue(reading({}, { revision: "rev-b" }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await waitFor(() => expect(titleField()).toHaveValue(FOUND_TITLE));

    await replaceManuscript(user);
    await screen.findByText(/uploaded/i, { selector: "p" });
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByText("From your previous file. Check it still applies.")).toBeInTheDocument();
    expect(titleField()).toHaveValue(FOUND_TITLE);
  });

  it("ignores a reply about the old file that arrives after the replacement began", async () => {
    const late = deferred<unknown>();
    vi.mocked(recordsApi.metadataSuggestions)
      .mockImplementationOnce(() => late.promise as never)
      .mockResolvedValue(reading({}, { state: "pending", revision: "rev-b" }) as never);
    const upload = deferred<unknown>();
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    vi.mocked(recordsApi.uploadManuscript).mockImplementationOnce(() => upload.promise as never);

    await user.click(screen.getByRole("button", { name: "Back" }));
    await user.click(screen.getByRole("button", { name: "Replace file" }));
    dropFile(pdf("Second_Draft.pdf"));
    late.resolve(reading({ title: TITLE }));
    upload.resolve({ data: { id: 42 } });
    await screen.findByText(/uploaded/i, { selector: "p" });
    await user.click(screen.getByRole("button", { name: "Continue" }));
    await screen.findAllByText("Reading your PDF…");

    expect(titleField()).toHaveValue("My Clearance Study");
    expect(filled("title")).not.toBeInTheDocument();
  });

  it("keeps the accepted file's values when a replacement is refused", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({ title: TITLE }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await waitFor(() => expect(titleField()).toHaveValue(FOUND_TITLE));
    vi.mocked(recordsApi.uploadManuscript).mockRejectedValueOnce({
      response: { status: 400, data: { abstract_file: ["This PDF is encrypted."] } },
    });

    await replaceManuscript(user);
    expect(await screen.findByRole("alert")).toHaveTextContent("This PDF is encrypted.");
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByRole("group", { name: "Filled in title" })).toBeInTheDocument();
    expect(titleField()).toHaveValue(FOUND_TITLE);
  });

  it("is never needed to submit: a failed suggestions request still lets the author finish", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockRejectedValue(new Error("Network Error"));
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await screen.findByText(NEUTRAL);

    await completeDetails(user);
    await user.click(screen.getByRole("button", { name: "Submit for review" }));

    await waitFor(() => expect(recordsApi.submit).toHaveBeenCalledWith(42));
  });

  it("shows no confidence value, and passes axe with notes and offers on screen", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({
      title: TITLE, abstract: ABSTRACT, keywords: entry(["irrigation"]),
    }) as never);
    const user = userEvent.setup();
    const { container } = await openNew();
    await completeManuscript(user);
    await screen.findByRole("group", { name: "Suggested keywords" });

    expect(screen.getByRole("dialog")).not.toHaveTextContent(/confiden|certain|\d+\s?%/i);
    await expectNoBlockingA11yViolations(container);
  });

  it("saves decisions with the values on Continue, without touching owners, adviser or routing", async () => {
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({ title: TITLE, abstract: ABSTRACT }) as never);
    const user = userEvent.setup();
    await openNew();
    await completeManuscript(user);
    await waitFor(() => expect(titleField()).toHaveValue(FOUND_TITLE));
    await chooseAdviser(user, "Maria C. Santos");

    await user.click(screen.getByRole("button", { name: "Continue" }));
    await screen.findByRole("heading", { name: "Manuscript" });

    const calls = vi.mocked(recordsApi.update).mock.calls;
    const body = calls[calls.length - 1][1];
    expect(body).toMatchObject({
      title: FOUND_TITLE,
      abstract: FOUND_ABSTRACT,
      adviser: 21,
      metadata_sources: {
        title: { state: "automatic", source_revision: "rev-a", previous: "My Clearance Study" },
        abstract: { state: "automatic", source_revision: "rev-a", previous: "" },
      },
    });
    expect(body).not.toHaveProperty("requested_itso");
  });

  describe("read by LlamaExtract (IR-846)", () => {
    const REGION = { page: 1, left: 72, top: 74, right: 194, bottom: 87 };
    const cited = <T,>(value: T, more: Record<string, unknown> = {}) => entry(value, {
      source: "llamaextract", basis: "cited_text", page: 1, region: REGION,
      matching_text: String(value), confidence: 0.97, low_confidence: false, ...more,
    });

    it("says which page each value is on, and quotes the PDF where its words differ", async () => {
      vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({
        title: cited(FOUND_TITLE, { auto_apply: true }),
        authors: cited(["Ana Cruz", "Ben Reyes"], { matching_text: "Ana Cruz and Ben Reyes", page: 2 }),
      }) as never);
      const user = userEvent.setup();
      await openNew();
      await completeManuscript(user);

      await waitFor(() => expect(titleField()).toHaveValue(FOUND_TITLE));
      expect(within(filled("title")!).getByText("Found on page 1")).toBeInTheDocument();
      // The title is the PDF's words exactly, so they are not repeated.
      expect(within(filled("title")!).queryByRole("blockquote")).not.toBeInTheDocument();
      expect(within(chip("authors")!).getByText("Found on page 2")).toBeInTheDocument();
      expect(within(chip("authors")!).getByRole("blockquote")).toHaveTextContent("Ana Cruz and Ben Reyes");
    });

    it("asks the author to check a low-confidence value, in words and never as a number", async () => {
      vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({
        abstract: cited(FOUND_ABSTRACT, { confidence: 0.62, low_confidence: true }),
        keywords: cited(["irrigation"], { confidence: 0.99 }),
      }) as never);
      const user = userEvent.setup();
      const view = await openNew();
      await completeManuscript(user);

      await waitFor(() => expect(chip("abstract")).toBeInTheDocument());
      expect(within(chip("abstract")!).getByText("Check this against your PDF.")).toBeInTheDocument();
      expect(within(chip("keywords")!).queryByText(/Check this/)).not.toBeInTheDocument();
      expect(screen.queryByText(/0\.62|0\.99|62%|99%/)).not.toBeInTheDocument();
      expect(abstractField()).toHaveValue("");
      await expectNoBlockingA11yViolations(view.container);
    });

    it("turns the preview to the page and highlights the lines on Show in PDF", async () => {
      vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({
        authors: cited(["Ana Cruz"], { page: 2, region: { ...REGION, page: 2 } }),
      }) as never);
      const user = userEvent.setup();
      await openNew();
      await completeManuscript(user);

      await waitFor(() => expect(chip("authors")).toBeInTheDocument());
      await user.click(within(chip("authors")!).getByRole("button", { name: "Show the authors in your PDF, page 2" }));

      expect(await screen.findByText("Reader at page 2, 1 highlighted")).toBeInTheDocument();
    });

    it("keeps focus in the form on Show in PDF when both panes are on screen", async () => {
      vi.stubGlobal("matchMedia", (query: string) => ({
        matches: query === "(min-width: 1024px)", addEventListener: vi.fn(), removeEventListener: vi.fn(),
      }));
      vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({
        authors: cited(["Ana Cruz"], { page: 2, region: { ...REGION, page: 2 } }),
      }) as never);
      const user = userEvent.setup();
      await openNew();
      await completeManuscript(user);

      await waitFor(() => expect(chip("authors")).toBeInTheDocument());
      const show = within(chip("authors")!).getByRole("button", { name: "Show the authors in your PDF, page 2" });
      await user.click(show);

      expect(await screen.findByText("Reader at page 2, 1 highlighted")).toBeInTheDocument();
      await new Promise((resolve) => requestAnimationFrame(resolve));
      expect(show).toHaveFocus();
    });

    it("offers no Show in PDF for a value with no page", async () => {
      vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(reading({
        keywords: cited(["irrigation"], { page: null, region: null, matching_text: null }),
      }) as never);
      const user = userEvent.setup();
      await openNew();
      await completeManuscript(user);

      await waitFor(() => expect(chip("keywords")).toBeInTheDocument());
      expect(within(chip("keywords")!).getByText("Found in your PDF")).toBeInTheDocument();
      expect(within(chip("keywords")!).queryByRole("button", { name: /Show the/ })).not.toBeInTheDocument();
    });
  });
});

describe("saving Details as the author works (IR-833)", () => {
  const titleField = () => screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });

  async function resumeAtDetails(overrides: Record<string, unknown> = {}) {
    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail({
      details_revision: 3, owners: [{ user: SELF_ID, email: "ktto@cit.edu" }], ...overrides,
    }) } as never);
    renderScreen(<PublishDialog />, { route: "/?publish=42" });
    await screen.findByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ });
  }

  it("saves a change a moment after typing stops, naming the revision it was made from", async () => {
    vi.mocked(recordsApi.update).mockResolvedValue({ data: { id: 42, details_revision: 4 } } as never);
    const user = userEvent.setup();
    await resumeAtDetails();

    await user.clear(titleField());
    await user.type(titleField(), "A Title Typed Today");

    await waitFor(() => expect(recordsApi.update).toHaveBeenCalled(), { timeout: 4000 });
    expect(vi.mocked(recordsApi.update).mock.calls[0][1]).toMatchObject({
      title: "A Title Typed Today",
      expected_details_revision: 3,
      metadata_sources: { title: { state: "authored" } },
    });
    expect(await screen.findByText("All changes saved.")).toBeInTheDocument();
  });

  it("does not save a field that would be refused, and says it is unsaved", async () => {
    vi.mocked(recordsApi.update).mockResolvedValue({ data: { id: 42, details_revision: 4 } } as never);
    const user = userEvent.setup();
    await resumeAtDetails();

    await user.clear(titleField());
    await user.type(titleField(), "Abc");

    await waitFor(() => expect(recordsApi.update).toHaveBeenCalled(), { timeout: 4000 });
    expect(vi.mocked(recordsApi.update).mock.calls[0][1]).not.toHaveProperty("title");
  });

  it("stops saving when a newer edit was saved elsewhere, and offers to reload", async () => {
    vi.mocked(recordsApi.update).mockRejectedValue({
      response: { status: 409, data: { code: "stale_edit", details_revision: 5, detail: "Changed elsewhere." } },
    });
    const user = userEvent.setup();
    await resumeAtDetails();

    await user.clear(titleField());
    await user.type(titleField(), "An Older Tab's Title");

    const alert = await screen.findByRole("alert", {}, { timeout: 4000 });
    expect(alert).toHaveTextContent("This draft was changed somewhere else");
    const tries = vi.mocked(recordsApi.update).mock.calls.length;
    await user.type(titleField(), " Again");
    await new Promise((resolve) => setTimeout(resolve, 2000));
    expect(recordsApi.update).toHaveBeenCalledTimes(tries);

    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail({ title: "The Newer Title", details_revision: 5 }) } as never);
    await user.click(within(alert).getByRole("button", { name: "Reload draft" }));
    await waitFor(() => expect(screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ })).toHaveValue("The Newer Title"));
  });

  it("reports a stale Continue instead of overwriting the newer draft", async () => {
    vi.mocked(recordsApi.update).mockRejectedValue({
      response: { status: 409, data: { code: "stale_edit", details_revision: 5, detail: "Changed elsewhere." } },
    });
    const user = userEvent.setup();
    await resumeAtDetails({ ...COMPLETE, adviser: null });
    await chooseAdviser(user, "Maria C. Santos");

    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("This draft was changed somewhere else");
    expect(screen.queryByRole("heading", { name: "Manuscript" })).not.toBeInTheDocument();
    expect(vi.mocked(recordsApi.update).mock.calls[0][1]).toMatchObject({ expected_details_revision: 3 });
  });

  it("says when a save failed, and Try again saves", async () => {
    vi.mocked(recordsApi.update)
      .mockRejectedValueOnce({ response: { status: 503, data: {} } })
      .mockResolvedValue({ data: { id: 42, details_revision: 4 } } as never);
    const user = userEvent.setup();
    await resumeAtDetails();

    await user.clear(titleField());
    await user.type(titleField(), "A Title Typed Today");

    expect(await screen.findByText("Your latest changes couldn't be saved.", {}, { timeout: 4000 })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Try again" }));
    await waitFor(() => expect(recordsApi.update).toHaveBeenCalledTimes(2));
  });
});

describe("every paper starts embargoed (ADR-052 as amended for IR-882)", () => {
  it("says so at Review, with nothing to answer or edit", async () => {
    const user = userEvent.setup();
    const { container } = await openNew();
    await completeManuscript(user);
    await completeDetails(user);

    expect(screen.getByText(/Your paper starts under embargo/)).toHaveTextContent(
      "can't be published until your Adviser or RDCO releases it",
    );
    expect(screen.queryByRole("heading", { name: "Embargo" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /embargo/i })).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("resumes a draft at its first incomplete step, never at a question", async () => {
    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail({ ...COMPLETE }) } as never);
    renderScreen(<PublishDialog />, { route: "/?publish=42" });

    expect(await screen.findByRole("heading", { name: "Manuscript" })).toBeInTheDocument();
    expect(screen.queryByRole("radiogroup", { name: /embargo/i })).not.toBeInTheDocument();
  });

  it("offers the PDF's suggestions, which are read inside IRIS", async () => {
    const user = userEvent.setup();
    vi.mocked(recordsApi.metadataSuggestions).mockResolvedValue(
      suggestions("ready", { title: "A found title that is long enough" }) as never,
    );
    await openNew();

    await completeManuscript(user);

    await waitFor(() => expect(recordsApi.metadataSuggestions).toHaveBeenCalled());
    await waitFor(() => expect(screen.getByRole("textbox", { name: /^(Title|Proposal title|Project title|Research title)/ })).toHaveValue("A found title that is long enough"));
  });
});

/** A Proposal's owner may let other users find it, at Review (ADR-032 §8, IR-1459). */
describe("the Discoverable choice", () => {
  const box = () => screen.findByRole("checkbox", { name: "Make this proposal Discoverable" });
  const submitIt = () => userEvent.click(screen.getByRole("button", { name: "Submit for review" }));

  async function reviewDraft(over: Record<string, unknown> = {}) {
    vi.mocked(recordsApi.detail).mockResolvedValue({ data: draftDetail({
      ...COMPLETE, record_type: "Proposal", proposal_visibility: "private", visibility_consent: CONSENT_TEXT, ...over,
    }) } as never);
    const view = renderScreen(<PublishDialog />, { route: "/?publish=42" });
    await screen.findByRole("button", { name: "Submit for review" });
    return view;
  }

  it("is off by default and says, word for word, what is shared", async () => {
    const { container } = await reviewDraft();
    expect(await box()).not.toBeChecked();
    expect(await box()).toHaveAccessibleDescription(
      "Other IRIS users can see your title, abstract and names, and IRIS's AI will compare your proposal with other open "
      + "proposals to suggest collaborators, and IRIS will share your proposal's contact person's email with the owners of a similar open proposal.",
    );
    await expectNoBlockingA11yViolations(container);
  });

  it("sends nothing about it when it is left off", async () => {
    await reviewDraft();
    await box();
    await submitIt();
    await screen.findByRole("link", { name: "Open paper" });
    expect(recordsApi.setVisibility).not.toHaveBeenCalled();
    expect(screen.queryByText(/find this proposal/)).not.toBeInTheDocument();
  });

  it("is stored once the Proposal is in review, not before", async () => {
    vi.mocked(recordsApi.setVisibility).mockResolvedValue({ data: { proposal_visibility: "discoverable" } } as never);
    await reviewDraft();
    await userEvent.click(await box());
    expect(recordsApi.setVisibility).not.toHaveBeenCalled();
    await submitIt();
    expect(await screen.findByText(/Other IRIS users can find this proposal now/)).toBeInTheDocument();
    expect(recordsApi.setVisibility).toHaveBeenCalledWith(42, "discoverable");
    expect(vi.mocked(recordsApi.submit).mock.invocationCallOrder[0])
      .toBeLessThan(vi.mocked(recordsApi.setVisibility).mock.invocationCallOrder[0]);
  });

  it("says the Proposal was submitted but is still private when storing it fails", async () => {
    vi.mocked(recordsApi.setVisibility).mockRejectedValue({ response: { status: 500, data: {} } });
    await reviewDraft();
    await userEvent.click(await box());
    await submitIt();
    expect(await screen.findByRole("alert")).toHaveTextContent("We couldn't make it Discoverable, so it's private.");
    expect(screen.getByRole("link", { name: "Open paper" })).toBeInTheDocument();
  });

  it("can't be agreed to when its text didn't arrive", async () => {
    await reviewDraft({ visibility_consent: null });
    expect(await screen.findByText(/This choice couldn't be loaded/)).toBeInTheDocument();
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
  });

  it("isn't offered on a Thesis", async () => {
    await reviewDraft({ record_type: "Thesis / Research" });
    expect(screen.queryByRole("region", { name: "Who can find it" })).not.toBeInTheDocument();
  });
});
