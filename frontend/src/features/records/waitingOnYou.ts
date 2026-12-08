/**
 * Where each kind of open request is answered on Paper View (IR-625). The
 * wording is the server's (`submitter_status`); only the place is the
 * client's, because only the client knows its own page.
 */
import type { WaitingItem } from "@/types/records";

/** The Overview's element that explains each kind, as a fragment id. */
export const WAITING_TARGET: Record<WaitingItem["kind"], string> = {
  revision: "revision-requested",
  document: "documents-requested",
};

/**
 * A revision lands on Overview's explanation and next steps; a document
 * request lands in Review's Documents tab (IR-1318).
 */
export const waitingHref = (recordId: number, item: Pick<WaitingItem, "kind">) =>
  item.kind === "revision"
    ? `/records/${recordId}?section=overview#${WAITING_TARGET.revision}`
    : `/records/${recordId}?section=review&documents=open`;
