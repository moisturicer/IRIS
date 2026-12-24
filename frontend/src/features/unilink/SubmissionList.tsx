import { Link } from "react-router-dom";

import { unilinkApi } from "@/api/unilink";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { LoadMore } from "@/components/shared/LoadMore";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { Skeleton } from "@/components/ui/Skeleton";
import { useFocusRefresh } from "@/hooks/useFocusRefresh";
import { pageParam, toPage, usePagedRead } from "@/hooks/usePagedRead";
import { submissionPath } from "@/lib/access";
import { failureMessage } from "@/lib/readFailure";
import { cn, formatDate } from "@/lib/utils";

import { DeleteSubmission } from "./DeleteSubmission";
import { stateLabel, submissionName } from "./words";

/** What you sent before, newest first. */
export function SubmissionList() {
  const read = usePagedRead(
    (page, signal) => unilinkApi.list({ signal, params: pageParam(page) }).then(({ data }) => toPage(data)), []);
  useFocusRefresh(read.refresh, read.status === "ready");

  if (read.status === "loading") return <Skeleton rows={3} label="Loading your submissions…" onRetry={read.retry} />;
  if (read.status !== "ready") {
    return <LoadFailedAlert message={failureMessage(read.error, { lead: "Your submissions didn't load." })} onRetry={read.retry} />;
  }
  if (read.rows.length === 0) {
    return <p className="text-body text-ink-quiet">Nothing yet. What you send is kept here until you delete it.</p>;
  }
  return (
    <>
      <ul aria-label="Your submissions" className="divide-y divide-divider border-y border-divider">
        {read.rows.map((item) => (
          <li key={item.id} className="flex items-start gap-2 py-3">
            <div className="min-w-0 flex-1">
              <Link to={submissionPath(item.id)}
                className={cn("break-words rounded-control text-body font-medium text-ink hover:text-accent", COLOUR_TRANSITION, FOCUS_RING)}>
                {submissionName(item)}
              </Link>
              <p className="text-small text-ink-quiet">
                {stateLabel(item.state)} · {item.kind === "proposal" ? "Proposal" : "Idea"} · {formatDate(item.created_at)}
              </p>
            </div>
            <DeleteSubmission item={item} iconOnly onDeleted={read.refresh} />
          </li>
        ))}
      </ul>
      <LoadMore className="mt-4" hasMore={read.hasMore} error={read.moreError} loading={read.loadingMore} onLoadMore={read.loadMore} />
    </>
  );
}
