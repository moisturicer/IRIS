/** The badge shows the API's `workflow_state_label`; only the colour comes from `workflow_state` (IR-259). */
import { describe, expect, it } from "vitest";

import { renderScreen, screen } from "@/test/render";

import { StatusBadge } from "./StatusBadge";

describe("StatusBadge", () => {
  it("shows the API's label for a workflow state, not a client-side one", () => {
    renderScreen(<StatusBadge state="final_review" label="Final review" />);

    expect(screen.getByText("Final review")).toBeInTheDocument();
  });
});
