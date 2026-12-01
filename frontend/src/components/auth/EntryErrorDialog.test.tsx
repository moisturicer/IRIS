/**
 * The entry screens' error dialog (IR-1303): a failed sign-in or registration
 * is said in front of the form, so the form itself never moves.
 */
import { useRef, useState } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderScreen, screen, userEvent, within } from "@/test/render";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { EntryErrorDialog, type EntryError } from "./EntryErrorDialog";

// jsdom supplies no layout; the shared trap excludes elements with no client
// rect. Supply geometry for this visible fixture, as AccountLockedModal's does.
beforeEach(() => {
  vi.spyOn(HTMLElement.prototype, "getClientRects").mockReturnValue(
    [new DOMRect(0, 0, 100, 44)] as unknown as DOMRectList,
  );
});
afterEach(() => vi.restoreAllMocks());

const FAILURE: EntryError = {
  title: "Invalid email or password",
  body: "Please check your credentials and try again.",
};

function Failing() {
  const [error, setError] = useState<EntryError | null>(null);
  const password = useRef<HTMLInputElement>(null);
  return <>
    <label htmlFor="pw">Password</label>
    <input id="pw" ref={password} />
    <button type="button" onClick={() => setError(FAILURE)}>Sign in</button>
    <EntryErrorDialog error={error} onClose={() => setError(null)} returnTo={password.current} />
  </>;
}

describe("the entry error dialog", () => {
  it("interrupts as an alert, named by its title and described by its message", async () => {
    renderScreen(<Failing />);
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    const dialog = screen.getByRole("alertdialog", { name: "Invalid email or password" });
    expect(dialog).toHaveAccessibleDescription("Please check your credentials and try again.");
    // The panel, not the X: after typing, the browser would outline a focused
    // X that nobody tabbed to (IR-1364).
    expect(dialog).toHaveFocus();
  });

  it("reaches its X with Tab and Shift+Tab, and Enter there closes it (IR-1364)", async () => {
    const user = userEvent.setup();
    renderScreen(<Failing />);
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    const close = within(screen.getByRole("alertdialog")).getByRole("button", { name: "Close" });

    await user.tab({ shift: true });
    expect(close).toHaveFocus();
    await user.tab();
    expect(close).toHaveFocus();
    await user.keyboard("{Enter}");

    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toHaveFocus();
  });

  // IR-1327: an X in the corner closes it, not a "Close" button. Its name is
  // still "Close", for a screen reader, but the word is not shown.
  it("closes with an X rather than a Close button", async () => {
    renderScreen(<Failing />);
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    const dialog = screen.getByRole("alertdialog");
    const close = within(dialog).getByRole("button", { name: "Close" });
    expect(close).toHaveTextContent(/^$/);
    expect(within(dialog).queryByText("Close")).not.toBeInTheDocument();
  });

  it("closes on Close and returns focus where the page asked", async () => {
    const user = userEvent.setup();
    renderScreen(<Failing />);
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await user.click(screen.getByRole("button", { name: "Close" }));

    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toHaveFocus();
  });

  it("closes on Escape", async () => {
    const user = userEvent.setup();
    renderScreen(<Failing />);
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await user.keyboard("{Escape}");

    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toHaveFocus();
  });

  it("has no blocking accessibility violations", async () => {
    const { container } = renderScreen(<Failing />);
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    await expectNoBlockingA11yViolations(container);
  });
});
