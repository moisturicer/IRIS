import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { unilinkApi } from "@/api/unilink";
import { Button } from "@/components/ui/Button";
import { submissionPath } from "@/lib/access";
import { fieldError } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import type { Submission } from "@/types/unilink";

import { asSent, draftOf, notOpenSteps, whyStopped } from "./words";

/** Why a search stopped and what to do next. */
export function StoppedNotice({ submission, onEdit }: { submission: Submission; onEdit?: () => void }) {
  const navigate = useNavigate();
  const [sending, setSending] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const { title, next, again } = whyStopped(submission.reason, submission.kind);

  const searchAgain = async () => {
    setSending(true);
    setFailure(null);
    try {
      const { data } = await unilinkApi.submit(submission.proposal ? { proposal: submission.proposal.id } : asSent(draftOf(submission)));
      navigate(submissionPath(data.id));
    } catch (err) {
      const reasons = (err as { response?: { data?: { reasons?: unknown } } }).response?.data?.reasons;
      const steps = Array.isArray(reasons) ? notOpenSteps(reasons.map(String)) : [];
      const refused = fieldError(err, "proposal", "text");
      setFailure(refused ? [refused, ...steps].join(" ") : failureMessage(err, { lead: "The search didn't start." }));
    }
    setSending(false);
  };

  return (
    <div className="mt-4 rounded-card border border-divider bg-surface p-4">
      <h3 className="flex items-start gap-2 text-heading font-semibold text-attention">
        <i className="fas fa-circle-exclamation mt-1" aria-hidden />{title}
      </h3>
      <p className="mt-1 text-body text-ink">
        {next}{(submission.gaps || submission.matches) && " What was found before it stopped is still here."}
      </p>
      {failure && <p role="alert" className="mt-3 text-small text-attention">{failure}</p>}
      <div className="mt-3 flex flex-wrap gap-2">
        {again && <Button type="button" size="page" loading={sending} onClick={() => void searchAgain()}>Search again</Button>}
        {onEdit && <Button type="button" size="page" variant={again ? "outline" : "primary"} onClick={onEdit}>Edit your proposal</Button>}
      </div>
    </div>
  );
}
