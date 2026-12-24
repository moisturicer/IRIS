/** One of your submissions: where its search is, and what you sent (IR-1458). */
import { Link, useNavigate, useParams } from "react-router-dom";

import { PageHeader } from "@/components/layout/PageHeader";
import { ReadFailedState } from "@/components/shared/ReadFailedState";
import { FOCUS_RING } from "@/components/ui/interaction";
import { Skeleton } from "@/components/ui/Skeleton";
import { NotFoundScreen } from "@/features/errors/NotFoundScreen";
import { pathFor } from "@/lib/access";
import { cn, formatDate } from "@/lib/utils";

import { DeleteSubmission } from "./DeleteSubmission";
import { StoppedNotice } from "./StoppedNotice";
import { SubmissionProgress } from "./SubmissionProgress";
import { useSubmission } from "./useSubmission";
import { isFinished, submissionName } from "./words";

export default function SubmissionPage() {
  const { id = "" } = useParams();
  // Keyed, so Search again opens the new submission with nothing left over from the old one.
  return <OneSubmission key={id} id={id} />;
}

function OneSubmission({ id }: { id: string }) {
  const navigate = useNavigate();
  const { status, error, retry, submission, unavailable } = useSubmission(id);

  if (unavailable) return <NotFoundScreen subject="Submission" />;
  if (status === "loading") return <Skeleton rows={4} label="Opening your submission…" onRetry={retry} />;
  if (!submission) {
    return <ReadFailedState interrupted={status === "interrupted"} what="submission" title="Your submission didn't load"
      lead="It's still saved." error={error} onRetry={retry} />;
  }

  return (
    <>
      <Link to={pathFor("unilink")} className={cn("mb-3 inline-flex min-h-11 items-center gap-2 rounded-control text-small font-semibold text-ink-quiet hover:text-ink md:min-h-9", FOCUS_RING)}>
        <i className="fas fa-arrow-left" aria-hidden />All submissions
      </Link>
      <PageHeader
        title={submissionName(submission)}
        description={`Sent ${formatDate(submission.created_at)}. Only you can see this page.`}
        actions={<DeleteSubmission item={submission} onDeleted={() => navigate(pathFor("unilink"))} />}
      />
      <div className="space-y-section-lg">
        {submission.state === "failed" && <StoppedNotice submission={submission} />}
        {!isFinished(submission.state) && <SubmissionProgress state={submission.state} />}
        {submission.state === "done" && <p role="status" className="text-body text-ink">This search has finished.</p>}
        <section aria-labelledby="unilink-sent" className="border-t border-divider pt-section-lg">
          <h2 id="unilink-sent" className="font-display text-title font-semibold text-ink">What you sent</h2>
          {submission.proposal ? (
            <p className="mt-2 text-body text-ink">
              The title and abstract of{" "}
              <Link to={`/records/${submission.proposal.id}`} className={cn("rounded-control font-medium text-accent underline underline-offset-2", FOCUS_RING)}>
                {submission.proposal.title}
              </Link>.
            </p>
          ) : (
            <p className="text-justified mt-2 whitespace-pre-line break-words text-body text-ink">{submission.text}</p>
          )}
        </section>
      </div>
    </>
  );
}
