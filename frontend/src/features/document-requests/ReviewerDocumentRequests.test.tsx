/**
 * The reviewer's Request documents strip, at the top of the Documents tab
 * (IR-262, IR-263; ADR-022 §3.4, §4). Changed deliberately by IR-1403: the
 * requests themselves, with Withdraw, are listed by the tab, each once over
 * the documents it asks for, and their tests moved to DocumentsTab.test.tsx.
 * Every query goes through the accessible tree.
 */
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, waitFor, within } from "@/test/render";
import { useAuthStore } from "@/store/auth.store";
import type { Party } from "@/types/records";

import { ReviewerDocumentRequests } from "./ReviewerDocumentRequests";

const documentRequests = vi.fn();

vi.mock("@/api/records", () => ({
  recordsApi: {
    documentRequests: (id: number) => documentRequests(id),
    documentRequestSlots: () => Promise.resolve({ data: [{ id: 3, name: "Ethics Clearance" }] }),
    createDocumentRequest: () => Promise.resolve({ data: {} }),
  },
}));

const RECORD_ID = 9;

function signInAs(roleName: string) {
  useAuthStore.setState({
    user: { id: 2, role_name: roleName } as never,
    isAuthenticated: true,
  } as never);
}

function renderBlock(canRequest: Party[] = [], onChanged = vi.fn(), reviewing = true) {
  return renderScreen(
    <ReviewerDocumentRequests
      reviewing={reviewing}
      record={{
        id: RECORD_ID,
        can_request_document: canRequest,
        current_holders: [{ party: "ierc", label: "IERC", opened_at: null, opened_by: null }],
      }}
      onChanged={onChanged}
    />,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  signInAs("IERC");
});

describe("ReviewerDocumentRequests", () => {
  it("offers Request documents when the API names a party", async () => {
    renderBlock(["ierc"]);

    expect(await screen.findByRole("button", { name: "Request documents" })).toBeInTheDocument();
  });

  it("says a request waits for Finish review once the dialog adds it", async () => {
    const user = userEvent.setup();
    const onChanged = vi.fn();
    renderBlock(["ierc"], onChanged);

    await user.click(await screen.findByRole("button", { name: "Request documents" }));
    const dialog = await screen.findByRole("dialog");
    await user.click(await within(dialog).findByRole("checkbox", { name: "Ethics Clearance" }));
    await user.type(within(dialog).getByRole("textbox", { name: /message to the owner/i }), "Missing.");
    await user.click(within(dialog).getByRole("button", { name: /add to review/i }));

    // A draft until the reviewer finishes (ADR-022 Amendment 9, IR-1325).
    expect(await screen.findByRole("status")).toHaveTextContent(
      "Added to your review. It is sent when you finish your review with Request changes or Comment only.");
    expect(onChanged).toHaveBeenCalled();
  });

  it("draws nothing for a viewer who reviews nothing, or may ask nobody, and loads no requests", async () => {
    const { container, unmount } = renderBlock(["ierc"], vi.fn(), false);
    expect(container).toBeEmptyDOMElement();
    unmount();

    const quiet = renderBlock([]);
    expect(quiet.container).toBeEmptyDOMElement();
    // The tab reads the requests; the strip has no list to load (IR-1403).
    await waitFor(() => expect(documentRequests).not.toHaveBeenCalled());
  });

  it("has no blocking accessibility violations", async () => {
    const { container } = renderBlock(["ierc"]);

    await screen.findByRole("button", { name: "Request documents" });
    await expectNoBlockingA11yViolations(container);
  });
});
