/** UniLink's pages and menu entry exist only while the server has it on (IR-1458, ADR-082 §14). */
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { render, screen, waitFor, within } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";

import { apiClient } from "@/api/client";
import { ROLES, type RoleName } from "@/lib/constants";
import { useAuthStore } from "@/store/auth.store";
import { useUniLinkStore } from "@/store/unilink.store";
import { makeUser, validToken } from "@/test/authFixtures";
import { routes, router as browserRouter } from "./index";

vi.mock("@/api/client", () => ({ apiClient: { get: vi.fn() } }));

const LIST = "/ai/unilink/submissions/";
const asked = () => vi.mocked(apiClient.get).mock.calls.filter(([url]) => String(url).startsWith(LIST)).length;

function serve(unilink: () => Promise<unknown>) {
  vi.mocked(apiClient.get).mockImplementation(((url: string) =>
    url.startsWith(LIST) ? unilink() : Promise.resolve({ data: { count: 0, results: [] } })) as never);
}

function visit(path: string, role: RoleName = ROLES.STUDENT) {
  useAuthStore.setState({ user: makeUser({ role_name: role }), accessToken: validToken(), authReady: true, isAuthenticated: true });
  render(<RouterProvider router={createMemoryRouter(routes, { initialEntries: [path] })} />);
}
const sidebar = () => within(screen.getByRole("complementary", { name: "Sidebar" }));

beforeEach(() => { browserRouter.dispose(); useUniLinkStore.setState({ availability: "unknown" }); });
afterEach(() => {
  vi.clearAllMocks();
  useAuthStore.setState({ user: null, accessToken: null, isAuthenticated: false });
});

it("opens from the menu while UniLink is on", async () => {
  serve(() => Promise.resolve({ data: { count: 0, results: [], next: null } }));
  visit("/unilink");
  expect(await screen.findByRole("heading", { level: 1, name: "Find a team" }, { timeout: 5_000 })).toBeInTheDocument();
  expect(sidebar().getByRole("link", { name: "UniLink" })).toHaveAttribute("aria-current", "page");
});

it.each(["/unilink", "/unilink/11111111-1111-4111-8111-111111111111"])(
  "is Page not found at %s while UniLink is off, with no menu entry", async (path) => {
    serve(() => Promise.reject({ response: { status: 404 } }));
    visit(path);
    expect(await screen.findByRole("heading", { level: 1, name: "Page not found" })).toBeInTheDocument();
    expect(sidebar().queryByRole("link", { name: "UniLink" })).not.toBeInTheDocument();
    expect(asked()).toBe(1);
  });

it("keeps the menu entry out when the answer says nothing either way, and offers another try", async () => {
  serve(() => Promise.reject({ response: { status: 500 } }));
  visit("/unilink");
  expect(await screen.findByRole("alert")).toHaveTextContent("This page didn't load");
  expect(sidebar().queryByRole("link", { name: "UniLink" })).not.toBeInTheDocument();
});

it("isn't in the System Admin's menu", async () => {
  serve(() => Promise.resolve({ data: { count: 0, results: [], next: null } }));
  visit("/notifications", ROLES.SYSTEM_ADMIN);
  await waitFor(() => expect(useUniLinkStore.getState().availability).toBe("on"));
  expect(sidebar().queryByRole("link", { name: "UniLink" })).not.toBeInTheDocument();
});
