import { beforeEach, describe, expect, it, vi } from "vitest";
import { useLocation } from "react-router-dom";
import { renderScreen, screen, userEvent } from "@/test/render";
import { ContinueProposal } from "./ContinueProposal";

vi.mock("@/api/records", () => ({ recordsApi: {
  recordTypes: vi.fn().mockResolvedValue({ data: [{ id: 3, name: "Project" }] }),
  continueAs: vi.fn().mockResolvedValue({ data: { id: 42 } }),
} }));

const { recordsApi } = await import("@/api/records");

function Address() {
  const location = useLocation();
  return <output aria-label="Address">{location.pathname}{location.search}</output>;
}

beforeEach(() => {
  vi.mocked(recordsApi.recordTypes).mockResolvedValue({ data: {
    count: 1, next: null, previous: null, results: [{ id: 3, name: "Project" }],
  } } as never);
  vi.mocked(recordsApi.continueAs).mockResolvedValue({ data: { id: 42 } } as never);
});

describe("Proposal continuation", () => {
  it("creates the chosen child and opens Publish at its draft", async () => {
    renderScreen(<><ContinueProposal recordId={12} /><Address /></>);
    await userEvent.click(screen.getByRole("button", { name: "Continue as Project" }));
    expect(recordsApi.continueAs).toHaveBeenCalledWith(12, 3);
    expect(await screen.findByText("/?publish=42")).toBeInTheDocument();
  });

  it("opens Publish over the page it was chosen on (IR-1258)", async () => {
    renderScreen(<><ContinueProposal recordId={12} /><Address /></>, { route: "/records/12?section=overview" });
    await userEvent.click(screen.getByRole("button", { name: "Continue as Project" }));
    expect(await screen.findByText("/records/12?section=overview&publish=42")).toBeInTheDocument();
  });

  it("shows a refusal and allows retry without navigating", async () => {
    vi.mocked(recordsApi.continueAs).mockRejectedValueOnce({ response: {
      status: 409, data: { detail: "This proposal has already been continued." },
    } });
    renderScreen(<><ContinueProposal recordId={12} /><Address /></>);
    await userEvent.click(screen.getByRole("button", { name: "Continue as Project" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("already been continued");
    expect(screen.getByRole("button", { name: "Continue as Project" })).toBeEnabled();
    expect(screen.getByLabelText("Address")).toHaveTextContent("/");
  });

  it("offers its creator Resume instead of the Continue buttons, and opens the draft (IR-1389)", async () => {
    renderScreen(<><ContinueProposal recordId={12}
      started={{ record_type_name: "Thesis / Research", started_by: "Juan Dela Cruz", draft_id: 42 }} /><Address /></>);
    expect(screen.queryByRole("button", { name: /Continue as/ })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Resume your Thesis / Research draft" }));
    expect(recordsApi.continueAs).not.toHaveBeenCalled();
    expect(await screen.findByText("/?publish=42")).toBeInTheDocument();
  });

  it("tells a co-owner who started it, with nothing to open (IR-1389)", () => {
    renderScreen(<ContinueProposal recordId={12}
      started={{ record_type_name: "Project", started_by: "Juan Dela Cruz", draft_id: null }} />);
    expect(screen.getByText("Juan Dela Cruz started a Project draft from this proposal.")).toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("offers every type but a Proposal, RDCO's own included, and no retired one (IR-1380)", async () => {
    vi.mocked(recordsApi.recordTypes).mockResolvedValue({ data: {
      count: 5, next: null, previous: null, results: [
        { id: 1, name: "Proposal" }, { id: 2, name: "Thesis / Research" }, { id: 3, name: "Project" },
        { id: 9, name: "Capstone Project" }, { id: 10, name: "Old Format", retired: true },
      ],
    } } as never);
    renderScreen(<ContinueProposal recordId={12} />);

    expect(await screen.findByRole("button", { name: "Continue as Capstone Project" })).toBeInTheDocument();
    expect(screen.getAllByRole("button").map((b) => b.textContent)).toEqual([
      "Continue as Thesis", "Continue as Project", "Continue as Capstone Project",
    ]);
  });
});

