/**
 * Adding co-owners by name (IR-1386). Every query goes through the accessible
 * tree, by role and accessible name.
 */
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, within } from "@/test/render";

import { OwnerPicker, type OwnerTag } from "./OwnerPicker";

const search = vi.fn();
vi.mock("@/api/people", () => ({ peopleApi: { search: (params: unknown) => search(params) } }));

const person = (id: number, first: string, last: string, department = "Computer Science") => ({
  id, first_name: first, middle_initial: "", last_name: last, role_label: "Student",
  college_name: "College of Computer Studies", department_name: department, course_name: "BSCS",
  photo_url: null, published_paper_count: 0,
});

const ME: OwnerTag = { id: 1, name: "Ada Reyes" };

function Harness({ adviserId = null }: { adviserId?: number | null }) {
  const [owners, setOwners] = useState<OwnerTag[]>([ME]);
  return (
    <OwnerPicker id="owners" label="Add an owner" mode="many" value={owners}
      onChange={setOwners} adviserId={adviserId} lockedId={ME.id} />
  );
}

beforeEach(() => {
  search.mockReset().mockResolvedValue({ data: { count: 3, next: null, results: [
    person(2, "Ben", "Cruz"), person(3, "Bea", "Lim", "Information Technology"), person(9, "Bert", "Adviser"),
  ] } });
});

describe("OwnerPicker", () => {
  it("searches students only, and shows each with their department", async () => {
    const user = userEvent.setup();
    renderScreen(<Harness />);

    await user.type(screen.getByRole("combobox", { name: "Add an owner" }), "Be");

    const bea = await screen.findByRole("option", { name: /Bea Lim/ });
    expect(bea).toHaveTextContent("Information Technology");
    expect(search).toHaveBeenCalledWith(expect.objectContaining({ q: "Be", role: "student" }));
  });

  it("adds the highlighted person with Enter, as a tag, and clears the box", async () => {
    const user = userEvent.setup();
    renderScreen(<Harness />);
    const box = screen.getByRole("combobox", { name: "Add an owner" });

    await user.type(box, "Be");
    await screen.findByRole("option", { name: /Ben Cruz/ });
    await user.keyboard("{ArrowDown}{Enter}");

    const tags = screen.getByRole("list", { name: "Owners" });
    expect(within(tags).getAllByRole("listitem").map((li) => li.textContent)).toEqual([
      expect.stringContaining("Ada Reyes"), expect.stringContaining("Ben Cruz"),
    ]);
    expect(box).toHaveValue("");
  });

  it("adds a person with a click, and removes them with their ✕", async () => {
    const user = userEvent.setup();
    renderScreen(<Harness />);

    await user.type(screen.getByRole("combobox", { name: "Add an owner" }), "Be");
    await user.click(await screen.findByRole("option", { name: /Bea Lim/ }));
    await user.click(screen.getByRole("button", { name: "Remove Bea Lim" }));

    expect(screen.getByRole("list", { name: "Owners" })).not.toHaveTextContent("Bea Lim");
  });

  it("keeps the person filling it in: their tag has no ✕", () => {
    renderScreen(<Harness />);

    expect(screen.getByRole("list", { name: "Owners" })).toHaveTextContent("Ada Reyes (you)");
    expect(screen.queryByRole("button", { name: "Remove Ada Reyes" })).not.toBeInTheDocument();
  });

  it("greys out someone already added and never offers the Adviser", async () => {
    const user = userEvent.setup();
    renderScreen(<Harness adviserId={9} />);
    await user.type(screen.getByRole("combobox", { name: "Add an owner" }), "Be");
    await user.click(await screen.findByRole("option", { name: /Ben Cruz/ }));

    await user.type(screen.getByRole("combobox", { name: "Add an owner" }), "Be");
    const ben = await screen.findByRole("option", { name: /Ben Cruz/ });

    expect(ben).toHaveAttribute("aria-disabled", "true");
    expect(ben).toHaveTextContent("Already an owner");
    expect(screen.queryByRole("option", { name: /Bert Adviser/ })).not.toBeInTheDocument();
  });

  it("says so when nobody matches", async () => {
    search.mockResolvedValue({ data: { count: 0, next: null, results: [] } });
    const user = userEvent.setup();
    renderScreen(<Harness />);

    await user.type(screen.getByRole("combobox", { name: "Add an owner" }), "Zed");

    expect(await screen.findByRole("status")).toHaveTextContent("No student matches that name.");
  });

  it("has no blocking accessibility violations", async () => {
    const user = userEvent.setup();
    renderScreen(<Harness />);
    await user.type(screen.getByRole("combobox", { name: "Add an owner" }), "Be");
    await screen.findByRole("option", { name: /Ben Cruz/ });

    await expectNoBlockingA11yViolations(document.body);
  });
});
