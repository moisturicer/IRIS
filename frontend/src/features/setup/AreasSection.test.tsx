/**
 * Setup's Areas (IR-1397): RDCO adds, renames, retires and restores the Areas
 * papers, Calls and interests are tagged with. Every query goes through the
 * accessible tree.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { setupApi, type SetupArea } from "@/api/setup";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, within } from "@/test/render";

import AreasSection from "./AreasSection";

const AI: SetupArea = { id: 1, name: "Artificial Intelligence", retired: false, papers: 4, calls: 1 };
const IOT: SetupArea = { id: 2, name: "Internet of Things", retired: true, papers: 2, calls: 0 };
const answer = <T,>(data: T) => ({ data }) as never;

beforeEach(() => {
  vi.restoreAllMocks();
});

describe("Setup's Areas", () => {
  it("lists Areas in use and retired ones apart, each with how much carries it", async () => {
    vi.spyOn(setupApi, "areas").mockResolvedValue(answer([AI, IOT]));
    const { container } = renderScreen(<AreasSection />);

    const inUse = await screen.findByRole("region", { name: "In use" });
    expect(within(inUse).getByText("Artificial Intelligence")).toBeInTheDocument();
    expect(within(inUse).getByText("4 papers · 1 Call")).toBeInTheDocument();
    const retired = screen.getByRole("region", { name: "Retired" });
    expect(within(retired).getByRole("button", { name: "Restore Internet of Things" })).toBeInTheDocument();
    await expectNoBlockingA11yViolations(container);
  });

  it("adds an Area and says it can be chosen", async () => {
    const list = vi.spyOn(setupApi, "areas").mockResolvedValueOnce(answer([AI]));
    vi.spyOn(setupApi, "addArea").mockResolvedValue(answer({ ...AI, id: 3, name: "Robotics", papers: 0, calls: 0 }));
    list.mockResolvedValue(answer([AI, { ...AI, id: 3, name: "Robotics", papers: 0, calls: 0 }]));
    const user = userEvent.setup();
    renderScreen(<AreasSection />);

    await user.type(await screen.findByRole("textbox", { name: "New Area" }), "Robotics");
    await user.click(screen.getByRole("button", { name: "Add Area" }));

    expect(setupApi.addArea).toHaveBeenCalledWith("Robotics");
    expect(await screen.findByRole("status")).toHaveTextContent("Robotics is added");
  });

  it("shows the server's reason when a name is taken", async () => {
    vi.spyOn(setupApi, "areas").mockResolvedValue(answer([AI]));
    vi.spyOn(setupApi, "addArea").mockRejectedValue({
      isAxiosError: true, response: { status: 400, data: { detail: 'There is already an Area called "artificial intelligence".' } },
    });
    const user = userEvent.setup();
    renderScreen(<AreasSection />);

    await user.type(await screen.findByRole("textbox", { name: "New Area" }), "artificial intelligence");
    await user.click(screen.getByRole("button", { name: "Add Area" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("There is already an Area");
  });

  it("renames an Area, saying the new name shows everywhere it is used", async () => {
    vi.spyOn(setupApi, "areas").mockResolvedValue(answer([AI]));
    vi.spyOn(setupApi, "changeArea").mockResolvedValue(answer({ ...AI, name: "Machine Learning" }));
    const user = userEvent.setup();
    renderScreen(<AreasSection />);

    await user.click(await screen.findByRole("button", { name: "Rename Artificial Intelligence" }));
    const dialog = screen.getByRole("dialog", { name: "Rename Artificial Intelligence" });
    expect(within(dialog).getByText(/4 papers · 1 Call/)).toBeInTheDocument();
    const name = within(dialog).getByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Machine Learning");
    await user.click(within(dialog).getByRole("button", { name: "Rename" }));

    expect(setupApi.changeArea).toHaveBeenCalledWith(1, { name: "Machine Learning" });
    expect(await screen.findByRole("status")).toHaveTextContent("Artificial Intelligence is now Machine Learning");
  });

  it("retires an Area, saying what already has it keeps it", async () => {
    vi.spyOn(setupApi, "areas").mockResolvedValue(answer([AI]));
    vi.spyOn(setupApi, "changeArea").mockResolvedValue(answer({ ...AI, retired: true }));
    const user = userEvent.setup();
    renderScreen(<AreasSection />);

    await user.click(await screen.findByRole("button", { name: "Retire Artificial Intelligence" }));

    expect(setupApi.changeArea).toHaveBeenCalledWith(1, { retired: true });
    expect(await screen.findByRole("status")).toHaveTextContent("papers and Calls that have it keep it");
  });
});
