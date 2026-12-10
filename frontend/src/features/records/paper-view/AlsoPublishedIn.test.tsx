/**
 * "Also published in" on Paper View (IR-1387, ADR-076). Readers see approved
 * entries with links; owners also see where theirs stand and add, change or
 * remove them. Who may act comes from `capabilities`. Every query goes through
 * the accessible tree.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, within } from "@/test/render";
import type { Capability } from "@/features/records/capabilities";
import type { RecordDetail } from "@/types/records";

import { publicationEntriesApi, type PublicationEntry } from "@/api/publicationEntries";

import { AlsoPublishedIn } from "./AlsoPublishedIn";

vi.mock("@/api/publicationEntries", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/api/publicationEntries")>()),
  publicationEntriesApi: { list: vi.fn(), add: vi.fn(), edit: vi.fn(), remove: vi.fn() },
}));

const ACM: PublicationEntry = {
  id: 4, kind: "journal", kind_label: "Journal", venue: "ACM Digital Library", year: 2026,
  doi: "10.1145/3600000", url: "https://dl.acm.org/doi/10.1145/3600000", level: "international",
  level_label: "International",
};

const paper = (capabilities: Capability[] = []) => ({ id: 7, capabilities }) as unknown as RecordDetail;
const answer = <T,>(data: T) => ({ data }) as never;

beforeEach(() => {
  vi.mocked(publicationEntriesApi.list).mockReset();
  vi.mocked(publicationEntriesApi.add).mockReset();
});

describe("a reader", () => {
  it("sees an approved entry with its DOI and link to follow", async () => {
    vi.mocked(publicationEntriesApi.list).mockResolvedValue(answer([ACM]));
    const { container } = renderScreen(<AlsoPublishedIn record={paper()} />);

    const section = await screen.findByRole("region", { name: "Also published in" });
    expect(within(section).getByText("ACM Digital Library")).toBeInTheDocument();
    expect(within(section).getByRole("link", { name: "DOI 10.1145/3600000" }))
      .toHaveAttribute("href", "https://doi.org/10.1145/3600000");
    expect(within(section).getByRole("link", { name: "Open link to ACM Digital Library" }))
      .toHaveAttribute("href", ACM.url);
    expect(within(section).queryByRole("button", { name: /Edit|Remove|Add/ })).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("sees nothing where a paper has no approved entries", async () => {
    vi.mocked(publicationEntriesApi.list).mockResolvedValue(answer([]));
    renderScreen(<AlsoPublishedIn record={paper()} />);
    await vi.waitFor(() => expect(publicationEntriesApi.list).toHaveBeenCalled());
    expect(screen.queryByRole("region", { name: "Also published in" })).not.toBeInTheDocument();
  });
});

describe("an owner", () => {
  it("sees an entry waiting for RDCO and a declined one with RDCO's reason", async () => {
    vi.mocked(publicationEntriesApi.list).mockResolvedValue(answer([
      { ...ACM, state: "waiting", proposed: null, decline_reason: null },
      { ...ACM, id: 5, venue: "IEEE Xplore", state: "declined", proposed: null, decline_reason: "The DOI does not resolve." },
    ]));
    renderScreen(<AlsoPublishedIn record={paper(["add_publication_entry"])} />);

    expect(await screen.findByText(/Waiting for RDCO/)).toBeInTheDocument();
    expect(screen.getByText("Declined by RDCO: The DOI does not resolve.")).toBeInTheDocument();
  });

  it("adds an entry, which is sent to RDCO", async () => {
    vi.mocked(publicationEntriesApi.list).mockResolvedValue(answer([]));
    vi.mocked(publicationEntriesApi.add).mockResolvedValue(answer({ ...ACM, state: "waiting" }));
    const user = userEvent.setup();
    renderScreen(<AlsoPublishedIn record={paper(["add_publication_entry"])} />);

    await user.click(await screen.findByRole("button", { name: "Add where it was published" }));
    const dialog = screen.getByRole("dialog", { name: "Add where it was published" });
    await user.type(within(dialog).getByRole("textbox", { name: /Where it was published/ }), "ACM Digital Library");
    await user.type(within(dialog).getByRole("textbox", { name: /DOI/ }), "10.1145/3600000");
    await user.click(within(dialog).getByRole("button", { name: "Send to RDCO" }));

    expect(publicationEntriesApi.add).toHaveBeenCalledWith(7, expect.objectContaining({
      kind: "journal", venue: "ACM Digital Library", doi: "10.1145/3600000",
    }));
    expect(await screen.findByRole("status")).toHaveTextContent("Sent to RDCO.");
  });

  it("keeps the server's reason in the dialog when an entry is refused", async () => {
    vi.mocked(publicationEntriesApi.list).mockResolvedValue(answer([]));
    vi.mocked(publicationEntriesApi.add).mockRejectedValue({
      isAxiosError: true, response: { status: 400, data: { detail: "Give a DOI or a link, so readers can find it." } },
    });
    const user = userEvent.setup();
    renderScreen(<AlsoPublishedIn record={paper(["add_publication_entry"])} />);

    await user.click(await screen.findByRole("button", { name: "Add where it was published" }));
    const dialog = screen.getByRole("dialog", { name: "Add where it was published" });
    await user.type(within(dialog).getByRole("textbox", { name: /Where it was published/ }), "ACM");
    await user.click(within(dialog).getByRole("button", { name: "Send to RDCO" }));

    expect(await within(dialog).findByRole("alert")).toHaveTextContent("Give a DOI or a link");
  });
});

describe("entries going with the submission (IR-1412)", () => {
  const WITH: PublicationEntry = { ...ACM, id: 9, venue: "IEEE Xplore", state: "with_submission", state_label: "Public once the paper is published", proposed: null };

  it("under the abstract, a reviewer sees an authors' entry marked as not yet public, and nothing to change", async () => {
    vi.mocked(publicationEntriesApi.list).mockResolvedValue(answer([WITH]));
    const { container } = renderScreen(<AlsoPublishedIn record={paper()} variant="overview" />);

    const section = await screen.findByRole("region", { name: "Also published in" });
    expect(within(section).getByText("IEEE Xplore")).toBeInTheDocument();
    expect(within(section).getByText("Added by the authors. Public once the paper is published.")).toBeInTheDocument();
    expect(within(section).queryByRole("button")).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("under the abstract, leaves out entries waiting for RDCO or declined, and shows nothing when none is left", async () => {
    vi.mocked(publicationEntriesApi.list).mockResolvedValue(answer([
      { ...ACM, state: "waiting", state_label: "Waiting for RDCO" },
      { ...ACM, id: 5, state: "declined", state_label: "Declined", decline_reason: "No DOI." },
    ]));
    renderScreen(<AlsoPublishedIn record={paper(["add_publication_entry"])} variant="overview" />);

    await vi.waitFor(() => expect(publicationEntriesApi.list).toHaveBeenCalled());
    expect(screen.queryByRole("region", { name: "Also published in" })).not.toBeInTheDocument();
  });

  it("on a draft, an owner's entry is saved with the submission, not sent to RDCO", async () => {
    vi.mocked(publicationEntriesApi.list).mockResolvedValue(answer([]));
    vi.mocked(publicationEntriesApi.add).mockResolvedValue(answer(WITH));
    const user = userEvent.setup();
    const draft = { id: 7, capabilities: ["add_publication_entry"], pipeline_status: "draft" } as unknown as RecordDetail;
    renderScreen(<AlsoPublishedIn record={draft} />);

    await user.click(await screen.findByRole("button", { name: "Add where it was published" }));
    const form = screen.getByRole("dialog", { name: "Add where it was published" });
    expect(within(form).getByText(/goes with your submission/)).toBeInTheDocument();
    expect(within(form).queryByRole("button", { name: "Send to RDCO" })).not.toBeInTheDocument();
    expect(within(form).getByRole("button", { name: "Save" })).toBeInTheDocument();
  });
});
