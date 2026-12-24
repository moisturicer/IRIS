import { useState } from "react";

import { recordsApi } from "@/api/records";
import { unilinkApi } from "@/api/unilink";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Skeleton";
import { useApiRead } from "@/hooks/useApiRead";
import { fieldError } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import type { SubmissionRow } from "@/types/unilink";

import { OutsideNotice } from "./IdeaForm";
import { notOpenSteps } from "./words";

interface Refusal { id: number; message: string; steps: string[]; canPaste: boolean }

function refusalOf(id: number, err: unknown): Refusal {
  const data = (err as { response?: { data?: { reasons?: unknown } } } | null)?.response?.data;
  const reasons = Array.isArray(data?.reasons) ? data.reasons.map(String) : [];
  return {
    id,
    message: fieldError(err, "proposal") ?? failureMessage(err, { lead: "The search didn't start." }),
    steps: notOpenSteps(reasons),
    // Pasting an idea under IP protection would send out what ITSO is still holding back.
    canPaste: reasons.length > 0 && !reasons.includes("unreleased_ip"),
  };
}

/** Your own Proposals, each with Find partners. IRIS decides whether one is open; a refusal says why. */
export function OwnProposals({ onSent }: { onSent: (submission: SubmissionRow) => void }) {
  const read = useApiRead(async () => {
    const { data } = await recordsApi.mine();
    if (!Array.isArray(data)) throw new Error("Not a list of papers");
    return data.filter((item) => item.record_type_name === "Proposal");
  }, []);
  const [sending, setSending] = useState<number | null>(null);
  const [refusal, setRefusal] = useState<Refusal | null>(null);

  const start = async (id: number) => {
    setSending(id);
    setRefusal(null);
    try {
      const { data } = await unilinkApi.submit({ proposal: id });
      onSent(data);
    } catch (err) {
      setRefusal(refusalOf(id, err));
      setSending(null);
    }
  };

  if (read.status === "loading") return <Skeleton rows={2} label="Loading your proposals…" onRetry={read.retry} />;
  if (!read.data) return <LoadFailedAlert message={failureMessage(read.error, { lead: "Your proposals didn't load." })} onRetry={read.retry} />;
  if (read.data.length === 0) {
    return <p className="text-body text-ink-quiet">You have no proposals in IRIS yet. You can paste your idea above instead.</p>;
  }
  return (
    <div className="space-y-4">
      <OutsideNotice what="the proposal's title and abstract" />
      <ul aria-label="Your proposals" className="divide-y divide-divider border-y border-divider">
        {read.data.map((proposal) => (
          <li key={proposal.id} className="py-3">
            <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
              <p id={`proposal-${proposal.id}`} className="min-w-0 flex-1 basis-64 break-words text-body font-medium text-ink">{proposal.title}</p>
              <Button type="button" variant="outline" aria-describedby={`proposal-${proposal.id}`}
                loading={sending === proposal.id} disabled={sending !== null} onClick={() => void start(proposal.id)}>
                Find partners
              </Button>
            </div>
            {refusal?.id === proposal.id && (
              <div role="alert" className="mt-2 text-small text-ink">
                <p className="flex items-start gap-1.5 font-semibold text-attention">
                  <i className="fas fa-circle-exclamation mt-1" aria-hidden />{refusal.message}
                </p>
                {refusal.steps.length > 0 && (
                  <ul className="mt-1 list-disc space-y-1 pl-8">{refusal.steps.map((step) => <li key={step}>{step}</li>)}</ul>
                )}
                {refusal.canPaste && <p className="mt-1 pl-5">To try sooner, paste your idea as text above.</p>}
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
