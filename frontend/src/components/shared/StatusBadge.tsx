import { TONES } from "@/components/ui/statusTones";
import { cn } from "@/lib/utils";
import type { WorkflowState } from "@/types/records";

/**
 * A record's workflow state as a chip (IR-259). The words are the API's; only the tone is chosen here,
 * and every chip carries its label.
 */
const { quiet: QUIET, active: ACTIVE, attention: ATTENTION, settled: SETTLED } = TONES;

/** Exhaustive over `WorkflowState` (IR-341): a new state fails `tsc` until it has a tone. */
const WORKFLOW_COLORS: Record<WorkflowState, string> = {
  draft:                 QUIET,
  submitted:             QUIET,
  in_review:             ACTIVE,
  awaiting_document:     ACTIVE,
  awaiting_resubmission: ACTIVE,    // revision requested: recoverable, so soft; the icon marks it
  final_review:          ACTIVE,
  approved:              ACTIVE,    // proposal approved -- ongoing
  completed:             SETTLED,   // proposal research finished
  published:             SETTLED,
  rejected:              ATTENTION, // terminal rejection
  pending_delete:        ATTENTION,
};

/** States that stop a record carry a shape too, so a recoverable one never reads like a terminal one. */
const WORKFLOW_ICONS: Partial<Record<WorkflowState, string>> = {
  awaiting_resubmission: "fa-rotate-left", // revision requested: recoverable
  rejected:              "fa-ban",         // terminal
  pending_delete:        "fa-trash-can",
};
type StatusBadgeProps = { state: WorkflowState; label: string; compact?: boolean };

export function StatusBadge({ state, label, compact }: StatusBadgeProps) {
  const color = WORKFLOW_COLORS[state];
  const icon = WORKFLOW_ICONS[state];

  return (
    <span className={cn("inline-flex items-center gap-1 px-2.5 rounded-full text-2xs font-semibold", compact ? "min-h-5 leading-4" : "py-0.5", color)}>
      {icon && <i className={cn("fas", icon)} aria-hidden />}
      {label}
    </span>
  );
}
