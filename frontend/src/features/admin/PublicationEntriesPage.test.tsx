/**
 * RDCO's Publication entries (IR-1387, ADR-076): what owners sent, waiting.
 * Approving makes it public; declining needs a reason. A change to an approved
 * entry shows what is public now beside what it would become.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, within } from "@/test/render";

import { publicationEntriesApi, type QueuedEntry } from "@/api/publicationEntries";

import PublicationEntriesPage from "./PublicationEntriesPage";

vi.mock("@/api/publicationEntries", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/api/publicationEntries")>()),
  publicationEntriesApi: { queue: vi.fn(), approve: vi.fn(), decline: vi.fn() },
}));

const NEW: QueuedEntry = {
  id: 4, kind: "journal", kind_label: "Journal", venue: "ACM Digital Library", year: 2026,
  doi: "10.1145/3600000", url: "", level: "", level_label: "", state: "waiting", proposed: null,
  decline_reason: null, waiting: true, record: { id: 12, title: "Flood alerts over LoRa" },
  added_by: "Ana Cruz", created_at: "2026-12-01T08:00:00Z",
};
const CHANGE: QueuedEntry = {
  ...NEW, id: 5, state: "approved",
  proposed: { ...NEW, venue: "IEEE Xplore" },
};
const answer = <T,>(data: T) => ({ data }) as never;

beforeEach(() => {
  vi.mocked(publicationEntriesApi.queue).mockReset();
  vi.mocked(publicationEntriesApi.approve).mockReset();
  vi.mocked(publicationEntriesApi.decline).mockReset();
});

describe("RDCO's queue", () => {
  it("lists a new entry and a change, showing the change beside what is public", async () => {
    vi.mocked(publicationEntriesApi.queue).mockResolvedValue(answer([NEW, CHANGE]));
    const { container } = renderScreen(<PublicationEntriesPage />);

    expect(await screen.findByRole("heading", { name: "Publication entries" })).toBeInTheDocument();
    const items = await screen.findAllByRole("listitem");
    expect(within(items[0]).getByText(/A new entry from Ana Cruz/)).toBeInTheDocument();
    expect(within(items[1]).getByText("Public now")).toBeInTheDocument();
    expect(within(items[1]).getByText("IEEE Xplore")).toBeInTheDocument();
    expect(within(items[0]).getByRole("link", { name: "Flood alerts over LoRa" })).toHaveAttribute("href", "/records/12");
    await expectNoBlockingA11yViolations(container);
  });

  it("approves an entry and reads the queue again", async () => {
    vi.mocked(publicationEntriesApi.queue).mockResolvedValueOnce(answer([NEW])).mockResolvedValue(answer([]));
    vi.mocked(publicationEntriesApi.approve).mockResolvedValue(answer({}));
    const user = userEvent.setup();
    renderScreen(<PublicationEntriesPage />);

    await user.click(await screen.findByRole("button", { name: "Approve ACM Digital Library" }));
    expect(publicationEntriesApi.approve).toHaveBeenCalledWith(4);
    expect(await screen.findByText("Nothing waiting")).toBeInTheDocument();
  });

  it("declines with a reason the owners are sent", async () => {
    vi.mocked(publicationEntriesApi.queue).mockResolvedValue(answer([NEW]));
    vi.mocked(publicationEntriesApi.decline).mockResolvedValue(answer({}));
    const user = userEvent.setup();
    renderScreen(<PublicationEntriesPage />);

    await user.click(await screen.findByRole("button", { name: "Decline ACM Digital Library" }));
    const dialog = screen.getByRole("dialog", { name: "Decline this entry" });
    await user.type(within(dialog).getByRole("textbox"), "The DOI does not resolve.");
    await user.click(within(dialog).getByRole("button", { name: "Decline" }));
    expect(publicationEntriesApi.decline).toHaveBeenCalledWith(4, "The DOI does not resolve.");
  });
});
