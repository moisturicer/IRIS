/**
 * What a requested document is called, everywhere (IR-411; spec §4.10). Nothing is accepted or rejected
 * any more (ADR-022 Amendment 10): a sent document is supplied. "Replacement needed" is kept for items
 * rejected before then.
 */
import { TONES } from "@/components/ui/statusTones";
import type { DocumentRequestItem } from "@/types/records";

export type ItemStatus = "requested" | "supplied" | "replacement_needed";

export function itemStatus(item: Pick<DocumentRequestItem, "state" | "rejection_reason">): ItemStatus {
  switch (item.state) {
    case "uploaded":
    case "accepted":
      return "supplied";
    case "rejected":
      return "replacement_needed";
    case "missing":
      return item.rejection_reason ? "replacement_needed" : "requested";
  }
}

export const ITEM_STATUS_WORDS: Record<ItemStatus, string> = {
  requested:          "Requested",
  supplied:           "Supplied",
  replacement_needed: "Replacement needed",
};

/** Requested is with the owner, so active; supplied is settled; asked for again is attention. */
export const ITEM_STATUS_TONES: Record<ItemStatus, string> = {
  requested:          TONES.active,
  supplied:           TONES.settled,
  replacement_needed: TONES.attention,
};

export function ItemStatusChip({ item }: { item: Pick<DocumentRequestItem, "state" | "rejection_reason"> }) {
  const status = itemStatus(item);
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-label font-semibold ${ITEM_STATUS_TONES[status]}`}>
      {ITEM_STATUS_WORDS[status]}
    </span>
  );
}
