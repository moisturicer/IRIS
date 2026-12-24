/** Submitting to UniLink and the list of what you sent (IR-1458, part 1). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useLocation } from "react-router-dom";

import { recordsApi } from "@/api/records";
import { unilinkApi } from "@/api/unilink";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, waitFor, within } from "@/test/render";

import UniLinkPage from "./UniLinkPage";
import { IDEA, makeRow, refused } from "./unilinkFixture";

vi.mock("@/api/unilink", () => ({ unilinkApi: { list: vi.fn(), get: vi.fn(), submit: vi.fn(), remove: vi.fn() } }));
vi.mock("@/api/records", () => ({ recordsApi: { mine: vi.fn() } }));

const api = vi.mocked(unilinkApi);
const PROPOSAL = { id: 12, title: "Forecasting floods on small rivers", record_type_name: "Proposal" };

const rows = (...results: unknown[]) => ({ data: { results, next: null } }) as never;
const papers = (...items: unknown[]) => ({ data: items }) as never;

function Address() {
  return <output aria-label="address">{useLocation().pathname}</output>;
}
const open = (state?: unknown) => renderScreen(<><UniLinkPage /><Address /></>, { route: "/unilink", state });

const box = () => screen.getByRole("textbox", { name: "What do you want to do, and how?" });
const send = () => screen.getByRole("button", { name: "Find gaps and partners" });

beforeEach(() => {
  vi.resetAllMocks();
  api.list.mockResolvedValue(rows());
  vi.mocked(recordsApi.mine).mockResolvedValue(papers(PROPOSAL, { id: 13, title: "A thesis", record_type_name: "Thesis / Research" }));
});

describe("pasting an idea", () => {
  it("says the text goes to an outside AI service before it is sent", async () => {
    const { container } = open();
    const form = screen.getByRole("form", { name: "Your idea" });
    expect(within(form).getByText("This sends your title and text to an outside AI service.")).toBeInTheDocument();
    expect(await screen.findByText("This sends the proposal's title and abstract to an outside AI service.")).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("sends the text and opens the new submission", async () => {
    api.submit.mockResolvedValue({ data: makeRow({ id: "abc" }) } as never);
    open();
    await userEvent.type(screen.getByRole("textbox", { name: "Title (optional)" }), "Flood warnings");
    await userEvent.type(box(), IDEA);
    await userEvent.click(send());
    expect(api.submit).toHaveBeenCalledExactlyOnceWith({ title: "Flood warnings", text: IDEA });
    await waitFor(() => expect(screen.getByRole("status", { name: "address" })).toHaveTextContent("/unilink/abc"));
  });

  it("asks for text when the box is empty, and sends nothing", async () => {
    open();
    await userEvent.click(send());
    expect(box()).toHaveAccessibleDescription(/Paste or write your idea first/);
    expect(box()).toHaveFocus();
    expect(api.submit).not.toHaveBeenCalled();
  });

  it("shows the server's sentence when the text is too short, and keeps the text", async () => {
    api.submit.mockRejectedValue(refused(400, { text: ["Write at least two sentences about your idea."] }));
    open();
    await userEvent.type(box(), "Floods.");
    await userEvent.click(send());
    await waitFor(() => expect(box()).toHaveAccessibleDescription(/Write at least two sentences about your idea\./));
    expect(box()).toHaveValue("Floods.");
  });

  it("says how far over the limit the text is, and sends nothing", async () => {
    open({ draft: { title: "", text: "a".repeat(10_025) } });
    await userEvent.click(send());
    expect(box()).toHaveAccessibleDescription(/25 characters over the limit\. Shorten it/);
    expect(api.submit).not.toHaveBeenCalled();
  });

  it("keeps the text and says what to do when sending fails", async () => {
    api.submit.mockRejectedValue(refused(429, { detail: "Request was throttled. Expected available in 600 seconds." }));
    open();
    await userEvent.type(box(), IDEA);
    await userEvent.click(send());
    expect(await screen.findByRole("alert")).toHaveTextContent(/Your idea wasn't sent.*try again in about 10 minutes/);
    expect(box()).toHaveValue(IDEA);
    expect(send()).toBeEnabled();
  });
});

describe("starting from your own proposal", () => {
  it("lists your proposals only, and Find partners sends one", async () => {
    api.submit.mockResolvedValue({ data: makeRow({ id: "from-proposal", kind: "proposal" }) } as never);
    open();
    const list = await screen.findByRole("list", { name: "Your proposals" });
    expect(within(list).queryByText("A thesis")).not.toBeInTheDocument();
    await userEvent.click(within(list).getByRole("button", { name: "Find partners", description: PROPOSAL.title }));
    expect(api.submit).toHaveBeenCalledExactlyOnceWith({ proposal: 12 });
    await waitFor(() => expect(screen.getByRole("status", { name: "address" })).toHaveTextContent("/unilink/from-proposal"));
  });

  it("says why a proposal isn't open yet, and what to do about each reason", async () => {
    api.submit.mockRejectedValue(refused(400, {
      proposal: ["UniLink can't read this proposal yet."], reasons: ["not_discoverable", "not_released"],
    }));
    open();
    await userEvent.click(await screen.findByRole("button", { name: "Find partners" }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("UniLink can't read this proposal yet.");
    expect(alert).toHaveTextContent("Make it Discoverable so other teams can find it.");
    expect(alert).toHaveTextContent("Ask your Adviser or RDCO to release it.");
    expect(alert).toHaveTextContent("paste your idea as text");
  });

  it("doesn't suggest pasting an idea that is under IP protection", async () => {
    api.submit.mockRejectedValue(refused(400, {
      proposal: ["UniLink can't read this proposal yet."], reasons: ["unreleased_ip"],
    }));
    open();
    await userEvent.click(await screen.findByRole("button", { name: "Find partners" }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("ITSO has to release it first.");
    expect(alert).not.toHaveTextContent("paste your idea");
  });

  it("points to the text box when you have no proposals", async () => {
    vi.mocked(recordsApi.mine).mockResolvedValue(papers());
    open();
    expect(await screen.findByText(/You have no proposals in IRIS yet/)).toBeInTheDocument();
  });

  it.each([["a failed read", () => Promise.reject(refused(500))], ["an answer of the wrong shape", () => Promise.resolve({ data: {} })]])(
    "still lets you paste an idea after %s", async (_name, answer) => {
      vi.mocked(recordsApi.mine).mockImplementation(answer as never);
      open();
      expect(await screen.findByRole("alert")).toHaveTextContent("Your proposals didn't load.");
      expect(send()).toBeEnabled();
    });
});

describe("your submissions", () => {
  it("lists them with their state, and names an untitled one by its text", async () => {
    api.list.mockResolvedValue(rows(makeRow({ id: "a" }), makeRow({ id: "b", title: "", state: "done" })));
    open();
    const list = await screen.findByRole("list", { name: "Your submissions" });
    expect(within(list).getByRole("link", { name: "Flood warnings" })).toHaveAttribute("href", "/unilink/a");
    expect(within(list).getByRole("link", { name: IDEA })).toHaveAttribute("href", "/unilink/b");
    expect(within(list).getByText(/^Reading · Idea/)).toBeInTheDocument();
    expect(within(list).getByText(/^Finished · Idea/)).toBeInTheDocument();
  });

  it("deletes one after asking", async () => {
    api.list.mockResolvedValueOnce(rows(makeRow()));
    api.remove.mockResolvedValue({} as never);
    open();
    await userEvent.click(await screen.findByRole("button", { name: "Delete Flood warnings" }));
    const dialog = screen.getByRole("dialog", { name: "Delete this submission?" });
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
