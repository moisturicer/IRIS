import { recordsApi } from "@/api/records";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { Skeleton } from "@/components/ui/Skeleton";
import { SELECTED } from "@/components/ui/highlightRoles";
import { COLOUR_TRANSITION } from "@/components/ui/interaction";
import { useApiRead } from "@/hooks/useApiRead";
import { fieldError } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import { cn } from "@/lib/utils";

import { notOpenSteps } from "./words";

export interface Refusal { id: number; message: string; steps: string[]; canType: boolean }

export function refusalOf(id: number, err: unknown): Refusal {
  const data = (err as { response?: { data?: { reasons?: unknown } } } | null)?.response?.data;
  const reasons = Array.isArray(data?.reasons) ? data.reasons.map(String) : [];
  return {
    id,
    message: fieldError(err, "proposal") ?? failureMessage(err, { lead: "The search didn't start." }),
    steps: notOpenSteps(reasons),
    // Typing an idea under IP protection would send out what ITSO is still holding back.
    canType: reasons.length > 0 && !reasons.includes("unreleased_ip"),
  };
}

interface OwnProposalsProps {
  chosen: number | null;
  onChoose: (id: number) => void;
  refusal: Refusal | null;
  labelledBy: string;
}

/** Your own Proposals, to choose one. IRIS decides whether it is open; a refusal says why, on the one it is about. */
export function OwnProposals({ chosen, onChoose, refusal, labelledBy }: OwnProposalsProps) {
  const read = useApiRead(async () => {
    const { data } = await recordsApi.mine();
    if (!Array.isArray(data)) throw new Error("Not a list of papers");
    return data.filter((item) => item.record_type_name === "Proposal");
  }, []);

  if (read.status === "loading") return <Skeleton rows={2} label="Loading your proposals…" onRetry={read.retry} />;
  if (!read.data) return <LoadFailedAlert message={failureMessage(read.error, { lead: "Your proposals didn't load." })} onRetry={read.retry} />;
  if (read.data.length === 0) {
    return <p className="mt-2 text-body text-ink-quiet">You have no proposals in IRIS yet. Upload a PDF or type it instead.</p>;
  }
  return (
    <div role="radiogroup" aria-labelledby={labelledBy} className="mt-3 space-y-2">
      {read.data.map((proposal) => (
        <div key={proposal.id} className={cn("rounded-card border bg-surface", chosen === proposal.id ? SELECTED : "border-divider hover:border-field", COLOUR_TRANSITION,
          "has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-focus has-[:focus-visible]:ring-offset-2")}>
          <label className="flex min-h-11 cursor-pointer items-start gap-3 px-4 py-3">
            <input type="radio" name="unilink-proposal" value={proposal.id} checked={chosen === proposal.id} onChange={() => onChoose(proposal.id)}
              className="mt-1 h-4 w-4 shrink-0 accent-accent focus:outline-none" />
            <span className="min-w-0 break-words text-body font-medium text-ink">{proposal.title}</span>
          </label>
          {refusal?.id === proposal.id && (
            <div role="alert" className="px-4 pb-3 pl-11 text-small text-ink">
              <p className="flex items-start gap-1.5 font-semibold text-attention">
                <i className="fas fa-circle-exclamation mt-1" aria-hidden />{refusal.message}
              </p>
              {refusal.steps.length > 0 && (
                <ul className="mt-1 list-disc space-y-1 pl-5">{refusal.steps.map((step) => <li key={step}>{step}</li>)}</ul>
              )}
              {refusal.canType && <p className="mt-1">To try sooner, upload its PDF or type it.</p>}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
