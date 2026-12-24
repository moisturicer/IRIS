/** Screens render through this rather than `render`, so providers live in one place (IR-210). */
import { render, type RenderOptions, type RenderResult } from "@testing-library/react";
import { createMemoryRouter, parsePath, RouterProvider } from "react-router-dom";
import { createContext, useContext, useState, type ReactElement, type ReactNode } from "react";

export interface RenderScreenOptions extends Omit<RenderOptions, "wrapper"> {
  /** The entry the router starts on, e.g. for `?reason=session_expired`. */
  route?: string;
  /** Router state on that entry, as the route guard leaves it (IR-236). */
  state?: unknown;
}

/** The screen under test, handed to the router's one route through context so `rerender` reaches it. */
const Screen = createContext<ReactNode>(null);

function ScreenSlot() {
  return <>{useContext(Screen)}</>;
}

export function renderScreen(
  ui: ReactElement,
  { route = "/", state, ...options }: RenderScreenOptions = {},
): RenderResult {
  // A data router, so a screen may use `useBlocker` (IR-1312). One route matches every address.
  function Providers({ children }: { children: ReactNode }) {
    const [router] = useState(() =>
      createMemoryRouter([{ path: "*", element: <ScreenSlot /> }], {
        initialEntries: [{ ...parsePath(route), state }],
      }),
    );
    return (
      <Screen.Provider value={children}>
        <RouterProvider router={router} />
      </Screen.Provider>
    );
  }

  return render(ui, { wrapper: Providers, ...options });
}

export * from "@testing-library/react";
export { default as userEvent } from "@testing-library/user-event";
