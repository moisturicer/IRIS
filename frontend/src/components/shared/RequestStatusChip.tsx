import { TONES } from "@/components/ui/statusTones";
import { cn } from "@/lib/utils";

/**
 * A staff request's state (IR-363): word and icon, so never colour alone. An expired approval goes quiet
 * again; the caller shows the expiry beside it.
 */
export type RequestState = "pending" | "approved" | "declined" | "revoked" | "cancelled";

const STATES: Record<RequestState, { word: string; tone: string; icon: string }> = {
  pending:   { word: "Pending",   tone: TONES.quiet,     icon: "fa-clock" },
  approved:  { word: "Approved",  tone: TONES.settled,   icon: "fa-check" },
  declined:  { word: "Declined",  tone: TONES.attention, icon: "fa-xmark" },
  revoked:   { word: "Revoked",   tone: TONES.attention, icon: "fa-ban" },
  cancelled: { word: "Cancelled", tone: TONES.quiet,     icon: "fa-circle-minus" },
};

type RequestStatusChipProps = {
  state: RequestState;
  /** An approval whose grant has run out: quiet, with an hourglass. */
  expired?: boolean;
};

export function RequestStatusChip({ state, expired = false }: RequestStatusChipProps) {
  const { word, tone, icon } = STATES[state];
  const lapsed = expired && state === "approved";
  const shownIcon = lapsed ? "fa-hourglass-end" : icon;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-label font-semibold",
        lapsed ? TONES.quiet : tone,
      )}
    >
      <i className={cn("fas", shownIcon)} aria-hidden />
      {word}
    </span>
  );
}
