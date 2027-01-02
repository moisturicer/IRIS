/** Adding a proposal to UniLink, and the list of your proposals (IR-1458, IR-1469). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useLocation } from "react-router-dom";

import { recordsApi } from "@/api/records";
import { unilinkApi } from "@/api/unilink";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, waitFor, within } from "@/test/render";

import { readSheet, SheetError } from "./sheet";
import UniLinkPage from "./UniLinkPage";
import { IDEA, makeRow, refused } from "./unilinkFixture";
import { EMPTY_DRAFT } from "./words";

vi.mock("@/api/unilink", () => ({ unilinkApi: { list: vi.fn(), get: vi.fn(), submit: vi.fn(), remove: vi.fn() } }));
vi.mock("@/api/records", () => ({ recordsApi: { mine: vi.fn() } }));
vi.mock("./sheet", async (original) => ({ ...(await original<typeof import("./sheet")>()), readSheet: vi.fn() }));

const api = vi.mocked(unilinkApi);
const PROPOSAL = { id: 12, title: "Forecasting floods on small rivers", record_type_name: "Proposal" };
const SHEET = { title: "Mango check", text: IDEA, keywords: "Mango, Leaves", proponents: "Mia Sample, Juan Sample", adviser: "Ana Sample" };

const rows = (...results: unknown[]) => ({ data: { results, next: null } }) as never;
const papers = (...items: unknown[]) => ({ data: items }) as never;

function Address() {
  return <output aria-label="address">{useLocation().pathname}</output>;
}
const open = (state?: unknown) => renderScreen(<><UniLinkPage /><Address /></>, { route: "/unilink", state });

const way = (name: string) => userEvent.click(screen.getByRole("radio", { name }));
const field = (name: string) => screen.getByRole("textbox", { name });
const box = () => field("Abstract or brief description");
const need = async () => {
  const more = screen.queryByRole("button", { name: "Add what you can offer or need" });
  if (more) await userEvent.click(more);
  return field("What you need (optional)");
};
const send = () => screen.getByRole("button", { name: "Find teams", exact: true } as never);
const upload = async (container: HTMLElement) =>
  userEvent.upload(container.querySelector<HTMLInputElement>("input[type=file]")!, new File(["%PDF"], "sheet.pdf", { type: "application/pdf" }));

beforeEach(() => {
  vi.resetAllMocks();
  api.list.mockResolvedValue(rows());
  vi.mocked(recordsApi.mine).mockResolvedValue(papers(PROPOSAL, { id: 13, title: "A thesis", record_type_name: "Thesis / Research" }));
});

describe("uploading a proposal sheet", () => {
  it("fills in the form, keeps what was typed, and sends nothing by itself", async () => {
    vi.mocked(readSheet).mockResolvedValue(SHEET);
    const { container } = open();
    await way("Type it");
    await userEvent.type(await need(), "We need a drone.");
    await way("Upload a PDF");
    await upload(container);
    await waitFor(() => expect(field("Title of the research project (optional)")).toHaveValue("Mango check"));
    expect(field("Title of the research project (optional)")).toHaveFocus();
    expect(box()).toHaveValue(IDEA);
    expect(field("Keywords (optional)")).toHaveValue("Mango, Leaves");
    expect(field("Proponents (optional)")).toHaveValue("Mia Sample, Juan Sample");
    expect(field("Adviser (optional)")).toHaveValue("Ana Sample");
    expect(await need()).toHaveValue("We need a drone.");
    expect(screen.getByText("Filled in below. Check it against your sheet.")).toBeInTheDocument();
    expect(api.submit).not.toHaveBeenCalled();
    await expectNoBlockingA11yViolations(container);

    api.submit.mockResolvedValue({ data: makeRow({ id: "abc" }) } as never);
    await userEvent.click(send());
    expect(api.submit).toHaveBeenCalledExactlyOnceWith({ ...SHEET, need: "We need a drone." });
  });

  it("says what is wrong with a file, and the other ways still work", async () => {
    vi.mocked(readSheet).mockRejectedValue(new SheetError("no_text"));
    const { container } = open();
    await upload(container);
    expect(await screen.findByRole("alert")).toHaveTextContent(/It may be a scan or a photo.*or type it instead/);
    await way("Type it");
    expect(box()).toBeInTheDocument();
  });

  it("offers no search until there is a form to check, and still says where it goes", async () => {
    open();
    expect(screen.queryByRole("button", { name: "Find teams" })).not.toBeInTheDocument();
    expect(screen.getByText(/to an outside AI service\./, { selector: "strong" })).toBeInTheDocument();
  });
});

describe("typing a proposal", () => {
  it("says what goes to an outside AI service, and what doesn't, before it is sent", async () => {
    const { container } = open();
    await way("Type it");
    const form = within(screen.getByRole("form", { name: "Your proposal" }));
    expect(form.getByText(/title, description, keywords, and what you offer and need to an outside AI service/)).toBeInTheDocument();
    expect(form.getByText(/adviser's names stay in IRIS/)).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("sends what was typed, without the empty parts, and opens its page", async () => {
    api.submit.mockResolvedValue({ data: makeRow({ id: "abc" }) } as never);
    open();
    await way("Type it");
    await userEvent.type(field("Title of the research project (optional)"), "Flood warnings");
    await userEvent.type(box(), IDEA);
    await need();
    await userEvent.type(field("What you can offer (optional)"), "We have rain gauges.");
    await userEvent.click(send());
    expect(api.submit).toHaveBeenCalledExactlyOnceWith({ title: "Flood warnings", text: IDEA, have: "We have rain gauges." });
    await waitFor(() => expect(screen.getByRole("status", { name: "address" })).toHaveTextContent("/unilink/abc"));
  });

  it("keeps what was typed when the way changes and changes back", async () => {
    open();
    await way("Type it");
    await userEvent.type(box(), "Floods.");
    await way("Upload a PDF");
    expect(screen.queryByRole("textbox", { name: "Abstract or brief description" })).not.toBeInTheDocument();
    await way("Type it");
    expect(box()).toHaveValue("Floods.");
  });

  it("asks for the title and description first, and opens the rest when asked", async () => {
    open();
    await way("Type it");
    expect(screen.queryByRole("textbox", { name: "What you need (optional)" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add what you can offer or need" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Add keywords and names" }));
    expect(field("Keywords (optional)")).toHaveFocus();
    await userEvent.type(field("Keywords (optional)"), "a{Backspace}");
    expect(field("Keywords (optional)")).toHaveFocus();
  });

  it("asks for a description when there is none, and sends nothing", async () => {
    open();
    await way("Type it");
    await userEvent.click(send());
    expect(box()).toHaveAccessibleDescription(/Add a description first/);
    expect(box()).toHaveFocus();
    expect(api.submit).not.toHaveBeenCalled();
  });

  it("shows the server's sentence when the text is too short, and keeps the text", async () => {
    api.submit.mockRejectedValue(refused(400, { text: ["Write at least two sentences about your idea."] }));
    open();
    await way("Type it");
    await userEvent.type(box(), "Floods.");
    await userEvent.click(send());
    await waitFor(() => expect(box()).toHaveAccessibleDescription(/Write at least two sentences about your idea\./));
    expect(box()).toHaveValue("Floods.");
  });

  it("counts everything that is read toward one limit, and sends nothing over it", async () => {
    open({ draft: { ...EMPTY_DRAFT, text: "a".repeat(6_000), need: "b".repeat(4_025) } });
    await userEvent.click(send());
    expect(box()).toHaveAccessibleDescription(/25 characters over the limit\. Shorten it/);
    expect(api.submit).not.toHaveBeenCalled();
  });

  it("keeps the text and says what to do when sending fails", async () => {
    api.submit.mockRejectedValue(refused(429, { detail: "Request was throttled. Expected available in 600 seconds." }));
    open({ draft: { ...EMPTY_DRAFT, text: IDEA } });
    await userEvent.click(send());
    expect(await screen.findByRole("alert")).toHaveTextContent(/The search didn't start.*try again in about 10 minutes/);
    expect(box()).toHaveValue(IDEA);
    expect(send()).toBeEnabled();
  });
});

describe("the page", () => {
  it("links to the open proposals on Discover", () => {
    open();
    expect(screen.getByRole("link", { name: "Browse open proposals" })).toHaveAttribute("href", "/?tab=proposals");
  });
});

describe("your proposals in IRIS", () => {
  const iris = async () => within(await screen.findByRole("list", { name: "Submitted in IRIS" }));
  const start = async () => userEvent.click((await iris()).getByRole("button", { name: `Find teams for ${PROPOSAL.title}` }));

  it("lists your proposals only, says what is sent, and starts a search for one", async () => {
    api.submit.mockResolvedValue({ data: makeRow({ id: "from-proposal", kind: "proposal" }) } as never);
    const { container } = open();
    const list = await iris();
    expect(list.getAllByRole("listitem")).toHaveLength(1);
    expect(list.getByRole("link", { name: `Edit ${PROPOSAL.title} in IRIS` })).toHaveAttribute("href", "/records/12");
    expect(screen.getByText(/Find teams sends the title and abstract to an outside AI service\./)).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
    await start();
    expect(api.submit).toHaveBeenCalledExactlyOnceWith({ proposal: 12 });
    await waitFor(() => expect(screen.getByRole("status", { name: "address" })).toHaveTextContent("/unilink/from-proposal"));
  });

  it("opens a proposal already searched for, with its state", async () => {
    api.list.mockResolvedValue(rows(makeRow({ id: "p", kind: "proposal", state: "done", proposal: { id: 12, title: PROPOSAL.title } })));
    open();
    const list = await iris();
    expect(await list.findByRole("link", { name: PROPOSAL.title })).toHaveAttribute("href", "/unilink/p");
    expect(list.getByText("Search finished")).toBeInTheDocument();
    expect(list.queryByRole("button", { name: /Find teams/ })).not.toBeInTheDocument();
    expect(screen.getByText(/None yet\. A proposal you add/)).toBeInTheDocument();
  });

  it("says why a proposal isn't open yet, and what to do about each reason", async () => {
    api.submit.mockRejectedValue(refused(400, {
      proposal: ["UniLink can't read this proposal yet."], reasons: ["not_discoverable", "not_released"],
    }));
    open();
    await start();
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("UniLink can't read this proposal yet.");
    expect(alert).toHaveTextContent("Make it Discoverable so other teams can find it.");
    expect(alert).toHaveTextContent("Ask your Adviser or RDCO to release it.");
    expect(alert).toHaveTextContent("upload its PDF or type it");
  });

  it("doesn't suggest typing an idea that is under IP protection", async () => {
    api.submit.mockRejectedValue(refused(400, {
      proposal: ["UniLink can't read this proposal yet."], reasons: ["unreleased_ip"],
    }));
    open();
    await start();
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("ITSO has to release it first.");
    expect(alert).not.toHaveTextContent("type it");
  });

  it("says when you have none", async () => {
    vi.mocked(recordsApi.mine).mockResolvedValue(papers());
    open();
    expect(await screen.findByText(/None yet\. Proposals you submit in IRIS appear here\./)).toBeInTheDocument();
  });

  it.each([["a failed read", () => Promise.reject(refused(500))], ["an answer of the wrong shape", () => Promise.resolve({ data: {} })]])(
    "says so after %s, and typing still works", async (_name, answer) => {
      vi.mocked(recordsApi.mine).mockImplementation(answer as never);
      open();
      expect(await screen.findByRole("alert")).toHaveTextContent("Your proposals didn't load.");
      await way("Type it");
      expect(box()).toBeInTheDocument();
    });
});

describe("proposals added here", () => {
  it("lists them with their state, and names an untitled one by its text", async () => {
    api.list.mockResolvedValue(rows(makeRow({ id: "a" }), makeRow({ id: "b", title: "", state: "done" })));
    open();
    const list = within(await screen.findByRole("list", { name: "Private drafts" }));
    expect(list.getByRole("link", { name: "Flood warnings" })).toHaveAttribute("href", "/unilink/a");
    expect(list.getByRole("link", { name: IDEA })).toHaveAttribute("href", "/unilink/b");
    expect(list.getByText("Searching")).toBeInTheDocument();
    expect(list.getByText("Search finished")).toBeInTheDocument();
  });

  it("deletes one after asking", async () => {
    api.list.mockResolvedValueOnce(rows(makeRow()));
    api.remove.mockResolvedValue({} as never);
    open();
    await userEvent.click(await screen.findByRole("button", { name: "Delete Flood warnings" }));
    const dialog = screen.getByRole("dialog", { name: "Delete this search?" });
    expect(api.remove).not.toHaveBeenCalled();
    await userEvent.click(within(dialog).getByRole("button", { name: "Delete" }));
    expect(api.remove).toHaveBeenCalledExactlyOnceWith(makeRow().id);
    expect(await screen.findByText(/None yet\. A proposal you add/)).toBeInTheDocument();
  });

  it("says so when one wasn't deleted, and keeps it listed", async () => {
    api.list.mockResolvedValue(rows(makeRow()));
    api.remove.mockRejectedValue(refused(500));
    open();
    await userEvent.click(await screen.findByRole("button", { name: "Delete Flood warnings" }));
    const dialog = screen.getByRole("dialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Delete" }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent("It wasn't deleted.");
  });
});
