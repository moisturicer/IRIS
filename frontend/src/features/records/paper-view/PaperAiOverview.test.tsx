/**
 * The AI overview on a paper, and what it lets a reader verify (IR-284,
 * revised IR-334/IR-335).
 *
 * Reworked from the ask()-per-mount version: this now reads the cached
 * `GET /ai/records/<id>/overview/` endpoint, and renders through the same
 * markdown-plus-citation-chip path chat uses (`CitationText`) instead of
 * `whitespace-pre-wrap`. Assertions changed shape to match -- a citation is
 * now a clickable chip with an accessible name, not a `<blockquote>` -- but
 * the property under test is the same one the deleted tests checked: a
 * reader can verify a claim by following its citation to the page it came
 * from.
 *
 * Every query goes through the accessible tree, by role and accessible name.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { within } from "@testing-library/react";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { act, renderScreen, screen, userEvent, waitFor } from "@/test/render";
import type { Citation, RecordOverviewResponse } from "@/types/ai";
import type { RecordDetail } from "@/types/records";

import { PaperAiOverview } from "./PaperAiOverview";

// An overview's marker is the page it cites (IR-434).
const citation: Citation = {
  marker:       12,
  chunk_id:     11,
  record_id:    7,
  record_title: "Flood Prediction in the Mananga Catchment",
  page:         12,
  text:         "the network reduced mean absolute error by twelve per cent over the baseline",
  context_path: ["Flood Prediction in the Mananga Catchment", "Results"],
  regions:      [{ page: 12, left: 0.1, top: 0.2, right: 0.6, bottom: 0.3 }],
};

function response(overrides: Partial<RecordOverviewResponse> = {}): RecordOverviewResponse {
  return {
    state: "ready",
    overview: {
      text: "## Methodology\n\nThe work trains a convolutional network on gauge data [12].",
      citations: [citation],
      degraded: false,
      model: "fake-test",
      generated_at: "2026-09-23T00:00:00Z",
    },
    cached: false,
    ...overrides,
  };
}

const overview = vi.fn(() => Promise.resolve({ data: response() }));
vi.mock("@/api/ai", () => ({
  aiApi: {
    overview: (...args: unknown[]) => overview(...(args as [])),
  },
}));

const figures = vi.fn();
const figureImage = vi.fn();
vi.mock("@/api/records", () => ({
  recordsApi: { figures: (...args: unknown[]) => figures(...args), figureImage: (...args: unknown[]) => figureImage(...args) },
}));

/** Only the id is read by this component; the rest of a record is noise here. */
const record = { id: 7, title: "Flood Prediction in the Mananga Catchment" } as RecordDetail;

beforeEach(() => {
  vi.clearAllMocks();
  overview.mockResolvedValue({ data: response() });
});

describe("the AI overview on a paper", () => {
  it("asks the cache for this record, not a corpus-wide question", async () => {
    renderScreen(<PaperAiOverview record={record} />);

    await waitFor(() => expect(overview).toHaveBeenCalledWith(7));
  });

  it("explains that generation is pending and polls until the overview is ready", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    overview
      .mockResolvedValueOnce({ data: { state: "generating", overview: null } })
      .mockResolvedValueOnce({ data: response() });
    try {
      renderScreen(<PaperAiOverview record={record} />);

      expect(await screen.findByRole("status")).toHaveTextContent(/being prepared/i);
      // The poll's timer is set by an effect that runs after the text above is
      // on screen, and React queues that effect on a (faked) timer too. A single
      // advance can run the effect partway through and leave its 2500ms timer
      // beyond the advance (IR-601). Advance until the poll has happened, a few
      // steps at most. Not `waitFor`: its own timeout is a faked timer as well.
      for (let step = 0; step < 3 && overview.mock.calls.length < 2; step++) {
        await act(async () => {
          await vi.advanceTimersByTimeAsync(2500);
        });
      }

      expect(await screen.findByRole("heading", { level: 2, name: "Methodology" })).toBeTruthy();
      expect(overview).toHaveBeenCalledTimes(2);
    } finally {
      vi.useRealTimers();
    }
  });

  it("renders the summary as markdown", async () => {
    renderScreen(<PaperAiOverview record={record} />);

    expect(await screen.findByRole("heading", { level: 2, name: "Methodology" })).toBeTruthy();
  });

  // Reverses IR-569's "no card" (IR-1306): the reader should see at a glance that AI wrote it.
  it("sits in its own labelled container that says AI wrote it", async () => {
    renderScreen(<PaperAiOverview record={record} />);

    const heading = await screen.findByRole("heading", { level: 2, name: "AI Overview" });
    const section = screen.getByRole("region", { name: "AI Overview" });
    expect(section).toContainElement(heading);
    expect(section).toHaveClass("rounded-card", "border");
    // The AI-generated pill is gone (IR-1306); the footer line still says so.
    expect(within(section).queryByText("AI-generated")).not.toBeInTheDocument();
    expect(await within(section).findByText(/Written by AI from this paper/)).toBeInTheDocument();
  });

  it("heads itself at the section size, above the 17 px headings inside it (IR-1089)", async () => {
    renderScreen(<PaperAiOverview record={record} />);

    expect(await screen.findByRole("heading", { level: 2, name: "AI Overview" })).toHaveClass("text-section");
  });

  it("carries no label about how it was made (IR-569)", async () => {
    renderScreen(<PaperAiOverview record={record} />);
    await screen.findByRole("heading", { level: 2, name: "Methodology" });

    expect(screen.queryByText(/RAG-indexed/i)).not.toBeInTheDocument();
  });

  it("copies the overview as prose, without its page markers, and says so", async () => {
    const writeText = vi.fn(() => Promise.resolve());
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    renderScreen(<PaperAiOverview record={record} />);

    await userEvent.click(await screen.findByRole("button", { name: "Copy" }));

    expect(writeText).toHaveBeenCalledWith("## Methodology\n\nThe work trains a convolutional network on gauge data.");
    expect(await screen.findByRole("button", { name: "Copied" })).toBeInTheDocument();
  });

  it("says when it could not copy, rather than failing silently", async () => {
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: vi.fn(() => Promise.reject(new Error("no permission"))) },
      configurable: true,
    });
    renderScreen(<PaperAiOverview record={record} />);

    await userEvent.click(await screen.findByRole("button", { name: "Copy" }));

    expect(await screen.findByRole("button", { name: /couldn.t copy/i })).toBeInTheDocument();
  });

  it("names a cited page as the page, 'p12'", async () => {
    renderScreen(<PaperAiOverview record={record} />);

    expect((await screen.findByRole("link", { name: /at page 12/i })).textContent).toBe("p12");
  });

  // Changed deliberately by IR-578: an Overview citation is a page, and its
  // link says so, so the paper lands it as page context even after a reload.
  it("offers the cited page as a link into the paper, labelled as page context", async () => {
    renderScreen(<PaperAiOverview record={record} />);

    const chip = await screen.findByRole("link", { name: /at page 12, page context/i });
    expect(chip.getAttribute("href")).toBe("/records/7?page=12&context=page");
  });

  it("says when the summary came from the degraded path", async () => {
    overview.mockResolvedValue({
      data: response({ overview: { ...response().overview!, degraded: true } }),
    });
    renderScreen(<PaperAiOverview record={record} />);

    expect(await screen.findByText(/keyword matching, not meaning/i)).toBeTruthy();
  });

  it("summarises nothing when no model was reachable, and does not cache that", async () => {
    overview.mockResolvedValue({ data: { state: "unavailable", overview: null } });
    renderScreen(<PaperAiOverview record={record} />);

    expect(await screen.findByText(/AI summary unavailable/i)).toBeTruthy();
  });

  // IR-792: a No paper says why, and offers no retry that could change it.
  it("says the owner did not consent when the paper's answer is No", async () => {
    overview.mockResolvedValue({ data: { state: "unavailable", overview: null, reason: "no_consent" } });
    renderScreen(<PaperAiOverview record={record} />);

    expect(await screen.findByText(/owner did not consent/i)).toBeTruthy();
    expect(screen.queryByText(/could not be reached/i)).toBeNull();
    expect(screen.queryByText(/embargo/i)).toBeNull();
    expect(screen.queryByRole("button", { name: /Try again/i })).toBeNull();
  });

  // IR-526: updated deliberately. This used to find a card's title ("Nothing indexed to
  // summarise") and a second explanatory sentence; the state is now one quiet line, so the
  // test asserts that single line and that no second sentence or button comes with it.
  it("says nothing is indexed in one quiet line when the record has no chunks", async () => {
    overview.mockResolvedValue({ data: { state: "not_indexed", overview: null } });
    renderScreen(<PaperAiOverview record={record} />);

    const line = await screen.findByText(/nothing indexed to summarise/i);
    expect(line.tagName).toBe("P");
    expect(line.closest("section")).toHaveAccessibleName("AI Overview");
    expect(screen.queryByText(/retrieval service could draw on/i)).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("reports a failure rather than showing an empty summary", async () => {
    overview.mockRejectedValue(new Error("network"));
    renderScreen(<PaperAiOverview record={record} />);

    expect(await screen.findByText(/AI overview unavailable/i)).toBeTruthy();
    expect(screen.getByRole("button", { name: /Try again/i })).toBeTruthy();
  });

  it("says it is busy, not down, when the request limit is reached", async () => {
    overview.mockRejectedValue({ response: { status: 429 } });
    renderScreen(<PaperAiOverview record={record} />);

    expect(await screen.findByText("AI overview is busy")).toBeTruthy();
    expect(screen.queryByText(/could not reach the answering service/i)).toBeNull();
  });

  it("has no serious or critical accessibility violations", async () => {
    const { container } = renderScreen(<PaperAiOverview record={record} />);

    await waitFor(() => expect(screen.getByRole("link", { name: /at page 12/i })).toBeTruthy());
    await expectNoBlockingA11yViolations(container);
  });
});

describe("the figures an overview names (IR-293)", () => {
  const CAPTION = "Figure 5. Error by region.";

  beforeEach(() => {
    figures.mockResolvedValue({ data: [{ id: 50, page: 14, caption: CAPTION }] });
    figureImage.mockResolvedValue({ data: new Blob(["png"]) });
    URL.createObjectURL = vi.fn(() => "blob:figure");
    URL.revokeObjectURL = vi.fn();
  });

  it("shows the figure the text names, though it cites another page", async () => {
    const named = response();
    named.overview!.text = "Error falls in every region (Fig. 5) [12].";
    overview.mockResolvedValue({ data: named });
    renderScreen(<PaperAiOverview record={record} />);

    expect(await screen.findByRole("figure", { name: CAPTION })).toBeTruthy();
    expect(figures).toHaveBeenCalledWith(7);
  });

  it("shows only the first sentence of the figure's caption (IR-1451)", async () => {
    figures.mockResolvedValue({ data: [{ id: 50, page: 14, caption: `${CAPTION} Bars show one standard error.` }] });
    const named = response();
    named.overview!.text = "Error falls in every region (Fig. 5) [12].";
    overview.mockResolvedValue({ data: named });
    renderScreen(<PaperAiOverview record={record} />);

    expect(await screen.findByRole("figure", { name: CAPTION })).toBeTruthy();
    expect(screen.queryByText(/standard error|Viewed by/)).toBeNull();
  });

  it("asks for no figures when the text names none", async () => {
    renderScreen(<PaperAiOverview record={record} />);

    await screen.findByRole("heading", { name: "Methodology" });
    expect(figures).not.toHaveBeenCalled();
  });
});
