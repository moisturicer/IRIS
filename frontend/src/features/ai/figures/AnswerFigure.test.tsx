/**
 * A figure under the claim it supports (IR-293), found through the accessible
 * tree: a figure named by the author's caption, holding a link to its page.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { fireEvent, renderScreen, screen, userEvent, waitFor } from "@/test/render";
import { useAuthStore } from "@/store/auth.store";
import type { Citation } from "@/types/ai";
import { CitationText } from "../components/CitationText";
import type { FiguresByRecord } from "./placeFigures";
import { RecordFiguresContext } from "./recordFigures";

const figureImage = vi.fn();
vi.mock("@/api/records", () => ({ recordsApi: { figureImage: (...args: unknown[]) => figureImage(...args) } }));

const CAPTION = "Figure 5. Accuracy by training size.";
const FIGURES: FiguresByRecord = {
  7: [
    { id: 50, page: 4, caption: CAPTION },
    { id: 60, page: 6, caption: "Figure 6. Cost by training size." },
    { id: 70, page: 7, caption: "Figure 7. Error by region." },
    { id: 80, page: 8, caption: "Figure 8. Error by month." },
  ],
};

const cite = (marker: number, over: Partial<Citation> = {}): Citation => ({
  marker, chunk_id: marker, record_id: 7, record_title: "Flood Prediction", page: 4,
  text: "We trained a network on gauge data; see Figure 6.", context_path: [], regions: [], ...over,
});

function answer(text: string, citations: Citation[], figures: FiguresByRecord = FIGURES, pageMarkers = false) {
  return renderScreen(
    <RecordFiguresContext.Provider value={figures}>
      <CitationText text={text} citations={citations} pageMarkers={pageMarkers} />
    </RecordFiguresContext.Provider>,
  );
}

const shown = async (count: number) => {
  await waitFor(() => expect(screen.queryAllByRole("img", { name: /^Figure from/ })).toHaveLength(count));
  return screen.queryAllByRole("figure").map((f) => document.getElementById(f.getAttribute("aria-labelledby")!)!.textContent);
};
const showsNothing = async () => {
  await Promise.resolve();
  expect(screen.queryByRole("figure")).toBeNull();
  expect(figureImage).not.toHaveBeenCalled();
};

beforeEach(() => {
  figureImage.mockReset().mockResolvedValue({ data: new Blob(["png"]) });
  URL.createObjectURL = vi.fn(() => "blob:figure");
  URL.revokeObjectURL = vi.fn();
});

describe("when a figure is shown", () => {
  it("shows the figure whose printed caption the answer cites", async () => {
    answer("Accuracy rises with more data [1].", [cite(1, { text: "Figure 5.  Accuracy by\ntraining size." })]);

    expect(await screen.findByRole("figure", { name: CAPTION })).toBeInTheDocument();
    expect(figureImage).toHaveBeenCalledWith(7, 50, expect.anything());
    const link = screen.getByRole("link", { name: /Figure from Flood Prediction, page 4/ });
    expect(link).toHaveAttribute("href", expect.stringMatching(/^\/records\/7\?page=4/));
  });

  it("shows the figure the answer names, on the figure's own page", async () => {
    answer("Accuracy rises with more data (Fig. 6) [1].", [cite(1)]);

    expect(await screen.findByRole("figure", { name: "Figure 6. Cost by training size." })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /page 6/ })).toHaveAttribute("href", "/records/7?page=6");
  });

  it("shows nothing when only the cited passage mentions a figure", async () => {
    answer("The network costs little to train [1].", [cite(1)]);
    await showsNothing();
  });

  it("shows nothing when the named figure could be another paper's", async () => {
    answer("Both rise with more data (Fig. 5) [1][2].", [cite(1), cite(2, { record_id: 8 })]);
    await showsNothing();
  });

  it("reads an uncited sentence as the paper's when the whole answer cites one", async () => {
    answer("Figure 5 shows the gain.\n\nThe network is small [1].", [cite(1)]);
    expect(await shown(1)).toEqual([CAPTION]);
  });

  it("shows nothing when two figures share the caption or the number", async () => {
    const twice = { 7: [{ id: 1, page: 4, caption: CAPTION }, { id: 2, page: 4, caption: CAPTION }] };
    answer("Accuracy rises (Fig. 5) [1].", [cite(1, { text: CAPTION })], twice);
    await showsNothing();
  });

  it("shows nothing for a cited passage with no text, or for a number in code or a formula", async () => {
    answer("The `Figure 5` label and $Figure 5$ [1].", [cite(1, { text: "" })], { 7: [...FIGURES[7], { id: 9, page: 4, caption: "" }] });
    await showsNothing();
  });

  it("draws nothing for an element the model writes itself", async () => {
    answer('Look: <iris-figure data-figure="7:50:0"></iris-figure> ![Figure 5](https://x.test/5.png) [1].', [cite(1)]);
    await showsNothing();
  });
});

describe("where it goes", () => {
  it("sits under the paragraph that points at it, once", async () => {
    const { container } = answer("First claim (Fig. 5) [1].\n\nSecond claim, also Fig. 5 [1].", [cite(1)]);
    await shown(1);
    const blocks = [...container.querySelectorAll("p, figure")].filter((n) => !n.closest("figure") || n.tagName === "FIGURE");
    expect(blocks.map((b) => b.tagName)).toEqual(["P", "FIGURE", "P"]);
  });

  it("stays inside the list item that points at it", async () => {
    answer("- One (Fig. 5) [1]\n- Two [1]", [cite(1)]);
    const figure = await screen.findByRole("figure", { name: CAPTION });
    expect(figure.closest("li")).toHaveTextContent("One");
  });

  it("shows the first three", async () => {
    answer("See Figures 5, 6, 7 and 8 [1].", [cite(1)]);
    expect(await shown(3)).toEqual(FIGURES[7].slice(0, 3).map((f) => f.caption));
  });
});

describe("what the reader gets", () => {
  it("leaves the answer as it was when the image cannot be fetched", async () => {
    figureImage.mockRejectedValue(new Error("404"));
    const { container } = answer("Accuracy rises (Fig. 5) [1].", [cite(1)]);

    await waitFor(() => expect(container.querySelector("figure")).toBeNull());
    expect(screen.getByText(/Accuracy rises/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Open Flood Prediction at page 4/ })).toBeInTheDocument();
  });

  it("leaves nothing behind when the bytes are not an image", async () => {
    answer("Accuracy rises (Fig. 5) [1].", [cite(1)]);
    fireEvent.error(await screen.findByRole("img", { name: /^Figure from/ }));
    expect(screen.queryByRole("figure")).toBeNull();
  });

  it("cuts a long caption in a chat answer until the reader asks for the rest", async () => {
    // jsdom lays nothing out, so say the caption is taller than its three lines.
    vi.spyOn(HTMLElement.prototype, "scrollHeight", "get").mockReturnValue(120);
    const long = `Figure 5. ${"A long caption. ".repeat(30)}`.trim();
    answer("Accuracy rises (Fig. 5) [1].", [cite(1)], { 7: [{ id: 50, page: 4, caption: long }] });

    const more = await screen.findByRole("button", { name: "Show more" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    await userEvent.setup().click(more);
    expect(screen.getByRole("button", { name: "Show less" })).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("figure", { name: long })).toBeInTheDocument();
    vi.restoreAllMocks();
  });

  it("offers no Show more for a caption that fits", async () => {
    answer("Accuracy rises (Fig. 5) [1].", [cite(1)]);
    await shown(1);
    expect(screen.queryByRole("button", { name: "Show more" })).toBeNull();
  });

  it("names the reader under the image in a chat answer, and draws nothing over it", async () => {
    useAuthStore.setState({ user: { first_name: "Ana", last_name: "Cruz", email: "ana@example.test" } as never });
    const { container } = answer("Accuracy rises (Fig. 5) [1].", [cite(1)]);
    const image = await screen.findByRole("img", { name: /^Figure from/ });
    Object.defineProperties(image, { naturalWidth: { value: 640 }, naturalHeight: { value: 480 } });
    fireEvent.load(image);

    expect(screen.getByText("Viewed by Ana Cruz (ana@example.test) via CIT-U IRIS")).toBeInTheDocument();
    expect(container.querySelector("figure svg")).toBeNull();
    useAuthStore.setState({ user: null });
    expect(image).toHaveStyle({ width: "427px", height: "320px" });
  });

  it("has no blocking accessibility violations", async () => {
    const { container } = answer("Accuracy rises (Fig. 5) [1].", [cite(1)]);
    await shown(1);
    await expectNoBlockingA11yViolations(container);
  });
});

describe("in the AI Overview (IR-1451)", () => {
  const overview = (caption = CAPTION) =>
    answer("Accuracy rises (Fig. 5) [4].", [cite(4)], { 7: [{ id: 50, page: 4, caption }] }, true);

  it("names no paper, since the page is already the paper's", async () => {
    overview();
    expect(await screen.findByRole("img", { name: /^Figure from page 4/ })).toBeInTheDocument();
  });

  it("shows a long caption's first sentence, with nothing to expand", async () => {
    // Taller than its lines, which is what brings Show more in a chat answer.
    vi.spyOn(HTMLElement.prototype, "scrollHeight", "get").mockReturnValue(120);
    overview(`${CAPTION} ${"Bars show one standard error. ".repeat(30)}`);

    expect(await screen.findByRole("figure", { name: CAPTION })).toBeInTheDocument();
    expect(screen.queryByText(/standard error/)).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
    vi.restoreAllMocks();
  });

  it("does not name the reader, and still opens the paper at the figure's page", async () => {
    useAuthStore.setState({ user: { first_name: "Ana", last_name: "Cruz", email: "ana@example.test" } as never });
    overview();

    expect(await screen.findByRole("link", { name: /Open the paper at this page/ })).toHaveAttribute("href", "/records/7?page=4");
    expect(screen.getByText("Page 4")).toBeInTheDocument();
    expect(screen.queryByText(/Viewed by|ana@example\.test/)).toBeNull();
    useAuthStore.setState({ user: null });
  });

  it("has no blocking accessibility violations", async () => {
    const { container } = overview();
    await shown(1);
    await expectNoBlockingA11yViolations(container);
  });
});
