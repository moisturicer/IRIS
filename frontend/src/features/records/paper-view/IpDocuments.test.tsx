/**
 * A paper's IP filing (IR-1356, ADR-077): whoever reads the paper's documents
 * sees each IP document's status; ITSO moves it. Every query goes through the
 * accessible tree.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

import { recordsApi } from "@/api/records";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { renderScreen, screen, userEvent, within } from "@/test/render";
import type { Capability } from "@/features/records/capabilities";
import type { IpDocument, RecordDetail } from "@/types/records";

import { IpDocuments } from "./IpDocuments";

vi.mock("@/api/records", () => ({ recordsApi: { ipDocuments: vi.fn(), setIpStatus: vi.fn() } }));

const PATENT: IpDocument = {
  slot: 5, name: "Patent Draft", kind: "patent", kind_label: "Patent", sent: true,
  state: "reviewed", state_label: "Reviewed", set_at: "2026-12-01T00:00:00Z",
};
const TRADEMARK: IpDocument = {
  slot: 8, name: "Trademark", kind: "trademark", kind_label: "Trademark", sent: false,
  state: null, state_label: null, set_at: null,
};
const paper = (capabilities: Capability[]) => ({ id: 7, capabilities }) as unknown as RecordDetail;
const answer = <T,>(data: T) => ({ data }) as never;

beforeEach(() => {
  vi.mocked(recordsApi.ipDocuments).mockReset().mockResolvedValue(answer([PATENT, TRADEMARK]));
  vi.mocked(recordsApi.setIpStatus).mockReset();
});

describe("a paper's IP filing", () => {
  it("shows an owner where each IP document stands, with nothing to change", async () => {
    const { container } = renderScreen(<IpDocuments record={paper(["read_ip_documents"])} />);

    const card = await screen.findByRole("region", { name: "IP filing" });
    expect(await within(card).findByText("Patent · Reviewed")).toBeInTheDocument();
    expect(within(card).getByText("Trademark · Not sent yet")).toBeInTheDocument();
    expect(within(card).queryByRole("combobox")).toBeNull();
    await expectNoBlockingA11yViolations(container);
  });

  it("is not shown, nor read, to someone who doesn't read the paper's documents", () => {
    renderScreen(<IpDocuments record={paper([])} />);
    expect(screen.queryByRole("region", { name: "IP filing" })).toBeNull();
    expect(recordsApi.ipDocuments).not.toHaveBeenCalled();
  });

  it("lets ITSO move a sent document, and offers nothing for one not sent", async () => {
    vi.mocked(recordsApi.setIpStatus).mockResolvedValue(answer({ ...PATENT, state: "filed", state_label: "Filed" }));
    const onChanged = vi.fn();
    const user = userEvent.setup();
    renderScreen(<IpDocuments record={paper(["read_ip_documents", "set_ip_status"])} onChanged={onChanged} />);

    const status = await screen.findByRole("combobox", { name: "Status of Patent Draft" });
    expect(screen.queryByRole("combobox", { name: "Status of Trademark" })).toBeNull();
    await user.selectOptions(status, "filed");

    expect(recordsApi.setIpStatus).toHaveBeenCalledWith(7, 5, "filed");
    expect(await screen.findByRole("status")).toHaveTextContent("Patent Draft is now Filed.");
    expect(onChanged).toHaveBeenCalled();
  });

  it("keeps the server's reason when a status is refused", async () => {
    vi.mocked(recordsApi.setIpStatus).mockRejectedValue({
      isAxiosError: true, response: { status: 400, data: { state: ["No Patent Draft has been sent yet."] } },
    });
    const user = userEvent.setup();
    renderScreen(<IpDocuments record={paper(["read_ip_documents", "set_ip_status"])} />);

    await user.selectOptions(await screen.findByRole("combobox", { name: "Status of Patent Draft" }), "approved");
    expect(await screen.findByRole("alert")).toHaveTextContent("No Patent Draft has been sent yet.");
  });
});
