/** What UniLink links a record to, on Paper View's Overview (ADR-082 §11, IR-1459). */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { recordsApi } from "@/api/records";
import { unilinkApi } from "@/api/unilink";
import { makeMatch, makePaper, refused } from "@/features/unilink/unilinkFixture";
import { useUniLinkStore } from "@/store/unilink.store";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, waitFor, within } from "@/test/render";
import type { RecordDetail } from "@/types/records";

import { OverviewSection } from "./OverviewSection";

vi.mock("@/api/records", () => ({
  recordsApi: { buildOn: vi.fn(), relatedResearch: vi.fn(), similar: vi.fn(), publicComments: vi.fn(), detail: vi.fn() },
}));
vi.mock("@/api/unilink", () => ({ unilinkApi: { list: vi.fn() } }));
vi.mock("@/api/ai", () => ({ aiApi: { overview: vi.fn(() => Promise.reject(new Error("not under test"))) } }));

const PROPOSAL = {
  id: 7, title: "Flood warnings", abstract: "We forecast floods.", record_type_name: "Proposal", pipeline_status: "in_review",
  workflow_state: "submitted", proposal_visibility: "discoverable", files: [], ip_kinds: [], authors: [], capabilities: [],
} as unknown as RecordDetail;
const PAPER = { ...PROPOSAL, record_type_name: "Thesis/Research", pipeline_status: "published", workflow_state: "published", proposal_visibility: "private" } as RecordDetail;

/** Only an owner is told whether it is Discoverable (`records/serializers.py`). */
const SEEN_BY_REVIEWER = { ...PROPOSAL, proposal_visibility: null } as RecordDetail;

const answer = (data: unknown) => vi.mocked(recordsApi.buildOn).mockResolvedValue({ data } as never);
const novelty = (...results: { id: number; title: string; score: number }[]) =>
  vi.mocked(recordsApi.relatedResearch).mockResolvedValue({ data: { checked: true, results, threshold: 0.7 } } as never);
const show = (record: RecordDetail, userIsOwner = true) =>
  renderScreen(<OverviewSection record={record} can={new Set()} userIsOwner={userIsOwner} viewerId={1} viewerName="Ana Sample"
    actions={null} onRecordReplaced={() => undefined} />);
const section = (name: string) => screen.findByRole("region", { name });
const TO_BUILD_ON = "Papers to build on";
const BUILDING_ON = "Open proposals that could build on this";

beforeEach(() => {
  vi.resetAllMocks();
  useUniLinkStore.setState({ availability: "on" });
  vi.mocked(recordsApi.similar).mockResolvedValue({ data: { results: [] } } as never);
  vi.mocked(recordsApi.publicComments).mockResolvedValue({ data: { comments: [], count: 0 } } as never);
  novelty();
});

describe("on an open proposal", () => {
  it("lists up to three papers, each with its label and both sentences", async () => {
    answer({ papers: [70, 71, 72, 73].map((id) => makePaper({ paper: { id, title: `Paper ${id}`, authors: ["Dee Sample"], year: 2024 } })) });
    const { container } = show(PROPOSAL);
    const papers = within(await section(TO_BUILD_ON));
    const items = await papers.findAllByRole("listitem");
    expect(items).toHaveLength(3);
    const first = within(items[0]);
    expect(first.getByRole("link", { name: "Paper 70" })).toHaveAttribute("href", "/records/70");
    expect(first.getByText("Could build on")).toBeInTheDocument();
    expect(first.getByText("You wrote")).toBeInTheDocument();
    expect(first.getByText(/Longer lead times are left for future work/)).toBeInTheDocument();
    expect(papers.queryByText(/continue/i)).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("doesn't tell a reviewer that they wrote the proposal's sentence", async () => {
    answer({ papers: [makePaper({ reason: "" })] });
    show(SEEN_BY_REVIEWER, false);
    expect(await screen.findByText("The proposal says")).toBeInTheDocument();
    expect(screen.queryByText("You wrote")).not.toBeInTheDocument();
  });

  it("shows a reviewer nothing when there are none, as the proposal may be private", async () => {
    answer({ papers: [] });
    show(SEEN_BY_REVIEWER, false);
    await waitFor(() => expect(recordsApi.buildOn).toHaveBeenCalledWith(7));
    await waitFor(() => expect(screen.queryByText(TO_BUILD_ON)).not.toBeInTheDocument());
  });

  it("says what comes first while the proposal is embargoed", async () => {
    answer({ papers: [] });
    show({ ...PROPOSAL, embargo: { state: "active", until: null } });
    expect(await screen.findByText(/after your Adviser or RDCO releases this proposal's embargo/)).toBeInTheDocument();
  });

  it("says so when no paper is close", async () => {
    answer({ papers: [] });
    show(PROPOSAL);
    expect(await screen.findByText("No published paper to build on has been found yet.")).toBeInTheDocument();
  });

  it("lists a paper once, and keeps its similarity figure", async () => {
    novelty({ id: 70, title: "Short-range flood nowcasting", score: 0.96 }, { id: 80, title: "River maps", score: 0.8 });
    answer({ papers: [makePaper()] });
    show(PROPOSAL);
    expect(await screen.findByText(/listed above, is 96% similar to this proposal/)).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /Short-range flood nowcasting/ })).toHaveLength(1);
    expect(screen.getByRole("link", { name: /River maps/ })).toBeInTheDocument();
  });

  it("never says nothing is similar when the only similar paper is listed above", async () => {
    novelty({ id: 70, title: "Short-range flood nowcasting", score: 0.96 });
    answer({ papers: [makePaper()] });
    show(PROPOSAL);
    await screen.findByText(/listed above, is 96% similar/);
    expect(screen.queryByText(/No published research here/)).not.toBeInTheDocument();
  });

  it("offers Try again when the papers don't load, and still shows the similarity check", async () => {
    vi.mocked(recordsApi.buildOn).mockRejectedValueOnce(refused(500));
    novelty({ id: 80, title: "River maps", score: 0.8 });
    show(PROPOSAL);
    expect(await screen.findByRole("link", { name: /River maps/ })).toBeInTheDocument();
    answer({ papers: [makePaper()] });
    await userEvent.click(await screen.findByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("link", { name: "Short-range flood nowcasting" })).toBeInTheDocument();
  });
});

it("asks nothing about a private proposal", async () => {
  show({ ...PROPOSAL, proposal_visibility: "private" });
  await screen.findByText(/No published research here/);
  expect(recordsApi.buildOn).not.toHaveBeenCalled();
  expect(screen.queryByText(TO_BUILD_ON)).not.toBeInTheDocument();
});

describe("on a published paper", () => {
  it("shows open proposals as cards that open", async () => {
    const { proposal } = makeMatch();
    answer({ proposals: [{ proposal }] });
    const { container } = show(PAPER, false);
    const found = within(await section(BUILDING_ON));
    expect(found.getByText(proposal.status_label)).toBeInTheDocument();
    expect(found.queryByRole("link")).not.toBeInTheDocument();
    expect(found.queryByText(/continue/i)).not.toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
    await userEvent.click(found.getByRole("button", { name: proposal.title }));
    expect(screen.getByRole("dialog", { name: proposal.title })).toBeInTheDocument();
  });

  it("never shows a private idea", async () => {
    answer({ proposals: [
      { proposal: null, title: "My private idea", text: "A secret sensor." }, { proposal: makeMatch().proposal },
    ] });
    show(PAPER, false);
    expect(await within(await section(BUILDING_ON)).findAllByRole("listitem")).toHaveLength(1);
    expect(screen.queryByText(/private idea|secret sensor/)).not.toBeInTheDocument();
  });

  it.each([["there are none", () => answer({ proposals: [] })], ["they don't load", () => vi.mocked(recordsApi.buildOn).mockRejectedValue(refused(500))]])(
    "stays silent when %s", async (_, arrange) => {
      arrange();
      show(PAPER, false);
      await waitFor(() => expect(recordsApi.buildOn).toHaveBeenCalled());
      await screen.findByText("No related works found for this paper.");
      expect(screen.queryByText(BUILDING_ON)).not.toBeInTheDocument();
      expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    });
});

describe("while UniLink is off", () => {
  it.each([["a proposal", PROPOSAL], ["a paper", PAPER]])("shows nothing about it on %s, and no error", async (_, record) => {
    useUniLinkStore.setState({ availability: "unknown" });
    vi.mocked(unilinkApi.list).mockRejectedValue(refused(404));
    show(record);
    await waitFor(() => expect(useUniLinkStore.getState().availability).toBe("off"));
    await screen.findByText(record === PAPER ? "No related works found for this paper." : /No published research here/);
    expect(recordsApi.buildOn).not.toHaveBeenCalled();
    expect(screen.queryByText(/build on/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("goes quietly when it was switched off since", async () => {
    vi.mocked(recordsApi.buildOn).mockRejectedValue(refused(404));
    show(PROPOSAL);
    await screen.findByText(/No published research here/);
    expect(screen.queryByText(TO_BUILD_ON)).not.toBeInTheDocument();
  });
});
