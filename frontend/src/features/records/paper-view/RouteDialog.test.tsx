/**
 * The routing dialog: *Accept & send…* and *Request review…*
 * (ADR-047 §1–§3, ADR-078). Every query goes through the accessible tree, by role and
 * accessible name.
 */
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, waitFor } from "@/test/render";
import type { RouteOptions } from "@/types/records";

import { RouteDialog } from "./RouteDialog";

const routeOptions = vi.fn();
const acceptAndRoute = vi.fn();
const route = vi.fn();

vi.mock("@/api/records", () => ({
  recordsApi: {
    routeOptions: (id: number) => routeOptions(id),
    acceptAndRoute: (id: number, body: unknown) => acceptAndRoute(id, body),
    route: (id: number, body: unknown) => route(id, body),
  },
}));

const RECORD_ID = 7;

// Changed deliberately by IR-1413 (ADR-078 §1): the Adviser's targets are the
// specialist offices and RDCO, and it chooses a path before anything is sent.
const RDCO_TARGET = { party: "rdco", label: "RDCO", members: [{ id: 51, name: "Rhea Director" }, { id: 52, name: "Rico Officer" }], already_holds: false, author_hint: null } satisfies RouteOptions["targets"][number];
const ADVISER_OPTIONS: RouteOptions = {
  from_party: "adviser", from_label: "Adviser", accept: true,
  targets: [
    { party: "itso", label: "ITSO", members: [{ id: 61, name: "Ines Tan" }], already_holds: false, author_hint: "The author flagged possible intellectual property." },
    { party: "ierc", label: "IERC", members: [], already_holds: false, author_hint: null },
    RDCO_TARGET,
  ],
};
const OFFICE_OPTIONS: RouteOptions = {
  from_party: "rdco", from_label: "RDCO", accept: false, suggested_offices: ["itso"],
  targets: [{ ...RDCO_TARGET, party: "itso", label: "ITSO" },
    { party: "ierc", label: "IERC", members: [], already_holds: false, author_hint: null }],
};

function open(mode: "accept" | "route" = "accept") {
  const onClose = vi.fn();
  const onRouted = vi.fn();
  const view = renderScreen(
    <RouteDialog recordId={RECORD_ID} mode={mode} onClose={onClose} onRouted={onRouted} />,
  );
  return { onClose, onRouted, container: view.container };
}

const submitButton = () => screen.getByRole("button", { name: "Accept & send" });
const why = () => screen.getByRole("textbox", { name: "Why? (required)" });

beforeEach(() => {
  routeOptions.mockReset().mockResolvedValue({ data: ADVISER_OPTIONS });
  acceptAndRoute.mockReset().mockResolvedValue({ data: {} });
  route.mockReset().mockResolvedValue({ data: {} });
});

describe("RouteDialog", () => {
  it("chooses nothing for the Adviser: no path, no office, and nothing to send", async () => {
    const { container } = open();
    const offices = await screen.findByRole("radio", { name: /To the offices that need to review it/ });
    const rdco = screen.getByRole("radio", { name: /Straight to RDCO/ });
    expect(offices).not.toBeChecked();
    expect(rdco).not.toBeChecked();
    expect(screen.queryByRole("checkbox", { name: /ITSO/ })).not.toBeInTheDocument();
    await userEvent.type(why(), "Ready.");
    expect(submitButton()).toBeDisabled();
    await expectNoBlockingA11yViolations(container);
  });
  it("sends straight to RDCO's pool, and suggests no office", async () => {
    const { onRouted } = open();
    await userEvent.click(await screen.findByRole("radio", { name: /Straight to RDCO/ }));
    expect(screen.queryByRole("checkbox", { name: /ITSO/ })).not.toBeInTheDocument();
    await userEvent.type(why(), "Institutional review.");
    await userEvent.click(submitButton());
    await waitFor(() => expect(onRouted).toHaveBeenCalledWith(["RDCO"]));
    expect(acceptAndRoute).toHaveBeenCalledWith(RECORD_ID, { reason: "Institutional review.", to: [{ party: "rdco" }] });
  });
  it("sends to the offices the Adviser ticks, never to RDCO with them", async () => {
    const { onRouted } = open();
    await userEvent.click(await screen.findByRole("radio", { name: /To the offices that need to review it/ }));
    expect(screen.queryByRole("checkbox", { name: "RDCO" })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("checkbox", { name: "ITSO" }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Ines Tan" }));
    await userEvent.click(screen.getByRole("checkbox", { name: "IERC" }));
    await userEvent.type(why(), "IP and ethics.");
    await userEvent.click(submitButton());
    await waitFor(() => expect(onRouted).toHaveBeenCalledWith(["ITSO", "IERC"]));
    expect(acceptAndRoute).toHaveBeenCalledWith(RECORD_ID, {
      reason: "IP and ethics.", to: [{ party: "itso", nominees: [61] }, { party: "ierc" }],
    });
  });
  it("nominates multiple RDCO officers", async () => {
    open();
    await userEvent.click(await screen.findByRole("radio", { name: /Straight to RDCO/ }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Rhea Director" }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Rico Officer" }));
    await userEvent.type(why(), "Institutional review.");
    await userEvent.click(submitButton());
    await waitFor(() => expect(acceptAndRoute).toHaveBeenCalledWith(RECORD_ID, { reason: "Institutional review.", to: [{ party: "rdco", nominees: [51, 52] }] }));
  });
  it("offices request the pool or multiple officers and see the Adviser's suggestions", async () => {
    routeOptions.mockResolvedValue({ data: OFFICE_OPTIONS });
    const { onRouted } = open("route");
    await userEvent.click(await screen.findByRole("checkbox", { name: "ITSO" }));
    expect(screen.getByText(/The Adviser suggested ITSO/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("checkbox", { name: "Rhea Director" }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Rico Officer" }));
    await userEvent.click(screen.getByRole("checkbox", { name: "IERC" }));
    await userEvent.type(screen.getByRole("textbox", { name: "Why? (required)" }), "IP and ethics.");
    await userEvent.click(screen.getByRole("button", { name: "Send request" }));
    await waitFor(() => expect(onRouted).toHaveBeenCalledWith(["ITSO", "IERC"]));
    expect(route).toHaveBeenCalledWith(RECORD_ID, { reason: "IP and ethics.", to: [{ party: "itso", nominees: [51, 52] }, { party: "ierc" }] });
  });
  it("requires officers for an office that already holds the record", async () => {
    routeOptions.mockResolvedValue({ data: { ...OFFICE_OPTIONS, targets: [{ ...OFFICE_OPTIONS.targets[0], already_holds: true }] } });
    open("route");
    await userEvent.click(await screen.findByRole("checkbox", { name: "ITSO already reviewing" }));
    await userEvent.type(screen.getByRole("textbox", { name: "Why? (required)" }), "Second opinion.");
    expect(screen.getByRole("button", { name: "Send request" })).toBeDisabled();
    await userEvent.click(screen.getByRole("checkbox", { name: "Rhea Director" }));
    expect(screen.getByRole("button", { name: "Send request" })).toBeEnabled();
  });
  it("keeps the reason and officers after a refusal", async () => {
    acceptAndRoute.mockRejectedValue({ response: { data: { detail: "Officer unavailable." } } });
    open();
    await userEvent.click(await screen.findByRole("radio", { name: /Straight to RDCO/ }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Rhea Director" }));
    await userEvent.type(why(), "Institutional review.");
    await userEvent.click(submitButton());
    expect(await screen.findByRole("alert")).toHaveTextContent("Officer unavailable.");
    expect(screen.getByRole("radio", { name: /Straight to RDCO/ })).toBeChecked();
    expect(screen.getByRole("checkbox", { name: "Rhea Director" })).toBeChecked();
    expect(why()).toHaveValue("Institutional review.");
  });
  it("says where an unnamed request goes, who is told when officers are named, and what the author flagged", async () => {
    open();
    await userEvent.click(await screen.findByRole("radio", { name: /To the offices that need to review it/ }));
    expect(screen.getByRole("checkbox", { name: "ITSO" })).toHaveAccessibleDescription("The author flagged possible intellectual property.");
    await userEvent.click(screen.getByRole("checkbox", { name: "IERC" }));
    expect(screen.getByText("Nobody picked: it goes to IERC's pool, and anyone there can claim it.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("checkbox", { name: "ITSO" }));
    await userEvent.click(screen.getByRole("checkbox", { name: "Ines Tan" }));
    expect(screen.getByText("Ines Tan is asked directly and told now.")).toBeInTheDocument();
  });
  it("reports failure to load offices", async () => {
    routeOptions.mockRejectedValue(new Error("offline")); open("route");
    expect(await screen.findByRole("alert")).toHaveTextContent("The offices could not be loaded.");
  });
  it("offers Try again when the offices did not load, and reads them again (IR-1078)", async () => {
    routeOptions.mockRejectedValueOnce(Object.assign(new Error("500"), { response: { status: 500 } }));
    open("route");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("IRIS took too long to answer. Try again.");
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("checkbox", { name: "RDCO" })).toBeInTheDocument();
    expect(routeOptions).toHaveBeenCalledTimes(2);
  });
});
