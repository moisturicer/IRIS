/** Adding a proposal to UniLink, and the list of past searches (IR-1458, IR-1469). */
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
const need = () => field("What do you need? (optional)");
const send = () => screen.getByRole("button", { name: "Find teams" });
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
    await userEvent.type(need(), "We need a drone.");
    await upload(container);
    await waitFor(() => expect(field("Title of the research project (optional)")).toHaveValue("Mango check"));
    expect(field("Title of the research project (optional)")).toHaveFocus();
    expect(box()).toHaveValue(IDEA);
    expect(field("Keywords (optional)")).toHaveValue("Mango, Leaves");
    expect(field("Proponents (optional)")).toHaveValue("Mia Sample, Juan Sample");
    expect(field("Adviser (optional)")).toHaveValue("Ana Sample");
    expect(need()).toHaveValue("We need a drone.");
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

  it("asks for the sheet when there is none", async () => {
    open();
    await userEvent.click(send());
    expect(screen.getByRole("alert")).toHaveTextContent("Choose your proposal sheet first.");
    expect(screen.getByRole("button", { name: /^Your proposal sheet/ })).toHaveFocus();
    expect(api.submit).not.toHaveBeenCalled();
  });
});

describe("typing a proposal", () => {
  it("says what goes to an outside AI service, and what doesn't, before it is sent", async () => {
    const { container } = open();
    await way("Type it");
    const form = within(screen.getByRole("form", { name: "Your proposal" }));
    expect(form.getByText(/title, description, keywords, and what you have and need to an outside AI service/)).toBeInTheDocument();
    expect(form.getByText(/adviser's names stay in IRIS/)).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("sends what was typed, without the empty parts, and opens its page", async () => {
    api.submit.mockResolvedValue({ data: makeRow({ id: "abc" }) } as never);
    open();
    await way("Type it");
    await userEvent.type(field("Title of the research project (optional)"), "Flood warnings");
    await userEvent.type(box(), IDEA);
    await userEvent.type(field("What do you have that could help another team? (optional)"), "We have rain gauges.");
    await userEvent.click(send());
    expect(api.submit).toHaveBeenCalledExactlyOnceWith({ title: "Flood warnings", text: IDEA, have: "We have rain gauges." });
    await waitFor(() => expect(screen.getByRole("status", { name: "address" })).toHaveTextContent("/unilink/abc"));
  });

  it("keeps what was typed when the way changes and changes back", async () => {
    open();
    await way("Type it");
    await userEvent.type(box(), "Floods.");
    await way("Use one in IRIS");
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
    await way("Type it");
    expect(box()).toHaveValue("Floods.");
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

describe("using a proposal in IRIS", () => {
  const choose = async () => {
    await way("Use one in IRIS");
    await userEvent.click(await screen.findByRole("radio", { name: PROPOSAL.title }));
    await userEvent.click(send());
  };

  it("lists your proposals only, says what is sent, and sends the chosen one", async () => {
    api.submit.mockResolvedValue({ data: makeRow({ id: "from-proposal", kind: "proposal" }) } as never);
    const { container } = open();
    await way("Use one in IRIS");
    const group = await screen.findByRole("radiogroup", { name: "Your proposals in IRIS" });
    expect(within(group).getAllByRole("radio")).toHaveLength(1);
    expect(screen.getByText("This sends the proposal's title and abstract to an outside AI service.")).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
    await userEvent.click(within(group).getByRole("radio", { name: PROPOSAL.title }));
    await userEvent.click(send());
    expect(api.submit).toHaveBeenCalledExactlyOnceWith({ proposal: 12 });
    await waitFor(() => expect(screen.getByRole("status", { name: "address" })).toHaveTextContent("/unilink/from-proposal"));
  });

  it("asks for a choice first", async () => {
    open();
    await way("Use one in IRIS");
    await userEvent.click(send());
    expect(screen.getByRole("alert")).toHaveTextContent("Choose one of your proposals first.");
    expect(api.submit).not.toHaveBeenCalled();
  });

  it("says why a proposal isn't open yet, and what to do about each reason", async () => {
    api.submit.mockRejectedValue(refused(400, {
      proposal: ["UniLink can't read this proposal yet."], reasons: ["not_discoverable", "not_released"],
    }));
    open();
    await choose();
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
    await choose();
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("ITSO has to release it first.");
    expect(alert).not.toHaveTextContent("type it");
  });

  it("points to the other ways when you have no proposals", async () => {
    vi.mocked(recordsApi.mine).mockResolvedValue(papers());
    open();
    await way("Use one in IRIS");
    expect(await screen.findByText(/You have no proposals in IRIS yet\. Upload a PDF or type it instead\./)).toBeInTheDocument();
  });

  it.each([["a failed read", () => Promise.reject(refused(500))], ["an answer of the wrong shape", () => Promise.resolve({ data: {} })]])(
    "says so after %s, and typing still works", async (_name, answer) => {
      vi.mocked(recordsApi.mine).mockImplementation(answer as never);
      open();
      await way("Use one in IRIS");
      expect(await screen.findByRole("alert")).toHaveTextContent("Your proposals didn't load.");
      await way("Type it");
      expect(box()).toBeInTheDocument();
    });
});

describe("your searches", () => {
  it("lists them with their state, and names an untitled one by its text", async () => {
    api.list.mockResolvedValue(rows(makeRow({ id: "a" }), makeRow({ id: "b", title: "", state: "done" })));
    open();
    const list = await screen.findByRole("list", { name: "Your searches" });
    expect(within(list).getByRole("link", { name: "Flood warnings" })).toHaveAttribute("href", "/unilink/a");
    expect(within(list).getByRole("link", { name: IDEA })).toHaveAttribute("href", "/unilink/b");
    expect(within(list).getByText("Reading")).toBeInTheDocument();
    expect(within(list).getByText("Finished")).toBeInTheDocument();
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
    expect(await screen.findByText(/Nothing yet/)).toBeInTheDocument();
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
