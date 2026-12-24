/**
 * RDCO's delete-request queue: approve or decline what is pending, read what is decided. Gated to staff
 * by ProtectedRoute; only admins can approve (backend: IsAdmin). Approving soft-deletes the record and
 * notifies the owner; declining restores it and needs a note, which the requester is sent (IR-688).
 * The reason column is the requester's; RDCO's own is its note (IR-1099).
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { recordsApi, type DeleteRequestCounts } from "@/api/records";
import { PageHeader }  from "@/components/layout/PageHeader";
import { Button }      from "@/components/ui/Button";
import { WARNING_NOTICE }  from "@/components/ui/fieldClasses";
import { Spinner }     from "@/components/ui/Spinner";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { EmptyState }  from "@/components/shared/EmptyState";
import { InterruptedState } from "@/components/shared/InterruptedState";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { errorDetail } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import { useUIStore } from "@/store/ui.store";
import { queueCountsChanged } from "@/lib/queueCounts";
import { LoadMore } from "@/components/shared/LoadMore";
import { useFocusAfterCommit } from "@/hooks/useFocusAfterCommit";
import { pageParam, toPage, usePagedRead } from "@/hooks/usePagedRead";
import { RequestStatusChip } from "@/components/shared/RequestStatusChip";
import { formatDate }  from "@/lib/utils";
import type { DeleteRequest } from "@/types/records";

import { RdcoNoteDialog, RdcoNoteLine } from "./RdcoNoteDialog";
import { useLiveRefresh } from "@/hooks/useLiveRefresh";

type Tab = "pending" | "approved" | "declined" | "all";
const TABS: readonly (readonly [Tab, string])[] = [
  ["pending", "Pending"], ["approved", "Approved"], ["declined", "Declined"], ["all", "All"],
];

const requesterName = (req: DeleteRequest) =>
  req.requested_by_name ?? req.requested_by_email ?? "the requester";

export default function DeleteRequestsPage() {
  const addToast = useUIStore((s) => s.addToast);
  const [approveTarget, setApproveTarget] = useState<DeleteRequest | null>(null);
  const [approving,     setApproving]     = useState(false);
  const [declining,    setDeclining]    = useState<DeleteRequest | null>(null);
  const [tab, setTab] = useState<Tab>("pending");
  // A failed read leaves a tab without a number rather than a stale one (IR-1138).
  const [counts, setCounts] = useState<DeleteRequestCounts | null>(null);
  const loadCounts = useCallback(() => {
    Promise.resolve()
      .then(() => recordsApi.deleteRequestCounts())
      .then(({ data }) => setCounts(data))
      .catch(() => setCounts(null));
  }, []);
  useEffect(loadCounts, [loadCounts]);
  // The row an approval came from is gone after the reload, so focus goes to the tab.
  const tabFocus = useFocusAfterCommit<HTMLButtonElement>();

  // Cancelled when the filter changes, so a slow earlier answer cannot replace the newer one (IR-914).
  const read = usePagedRead(
    (page, signal) =>
      recordsApi
        .listDeleteRequests({ ...(tab === "all" ? {} : { status: tab }), ...pageParam(page) }, { signal })
        .then(({ data }) => toPage(data)),
    [tab],
  );
  const loading = read.status === "loading";
  const requests = read.rows;
  // Live updates (ADR-073): RDCO's queues, reloaded quietly.
  useLiveRefresh(["queues"], read.refresh);

  const handleApprove = async () => {
    if (!approveTarget) return;
    const req = approveTarget;
    setApproving(true);
    try {
      await recordsApi.approveDeleteRequest(req.id);
      addToast({ type: "success", message: `Deletion of "${req.record_title}" approved.` });
      queueCountsChanged();
      loadCounts();
      read.retry();
      tabFocus.focusNext();
    } catch (err) {
      addToast({
        type: "error",
        message: errorDetail(err, "Failed to approve deletion. You may need admin privileges."),
      });
    } finally {
      setApproving(false);
      setApproveTarget(null);
    }
  };

  return (
    <div>
      <PageHeader
        title="Delete requests"
        description="Authors asking RDCO to remove a published record. Approving removes it from Discover and Ask IRIS; the audit log keeps the decision."
      />

      <div className={`mb-4 ${WARNING_NOTICE}`}>
        <i className="fas fa-exclamation-triangle mt-0.5 flex-shrink-0" aria-hidden />
        <span>
          Approving a deletion <strong>permanently removes</strong> the record from the system.
          Only approve when you are certain the record should be removed.
          Only RDCO can approve it.
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-2 mb-4">
        {TABS.map(([s, label]) => (
          <Button
            key={s}
            ref={tab === s ? tabFocus.ref : undefined}
            type="button"
            onClick={() => setTab(s)}
            aria-pressed={tab === s}
            variant="ghost"
            size="sm"
          >
            {label}
            {counts && <>{" "}<span className="tabular-nums text-ink-quiet">{counts[s]}</span></>}
          </Button>
        ))}
        <Button
          type="button"
          onClick={read.retry}
          disabled={loading}
          variant="outline"
          size="sm"
          className="ml-auto"
        >
          <i className={`fas fa-sync-alt text-label ${loading ? "animate-spin" : ""}`} aria-hidden />
          Refresh
        </Button>
      </div>

      {read.status === "failed" && (
        <LoadFailedAlert
          message={failureMessage(read.error, { lead: "The delete requests didn't load." })}
          onRetry={read.retry}
          className="mb-4"
        />
      )}

      {read.status === "interrupted" ? (
        <InterruptedState what="delete requests" onRetry={read.retry} />
      ) : loading ? (
        <div className="flex justify-center py-16"><Spinner size="lg" label="Loading delete requests" onRetry={read.retry} /></div>
      ) : read.status === "failed" ? null : requests.length === 0 ? (
        <EmptyState
          icon="fa-trash-alt"
          title="No delete requests"
          message={
            tab === "pending" ? "No deletions are pending approval."
            : tab === "all" ? "No one has asked to remove a record yet."
            : `No ${tab} requests yet.`
          }
        />
      ) : (
        <div className="bg-surface rounded-card border border-divider overflow-hidden">
          <div className="px-4 py-3 border-b border-divider">
            <span className="text-small text-ink-quiet font-medium">
              {requests.length} request{requests.length !== 1 ? "s" : ""}{read.hasMore ? " shown" : ""}
            </span>
          </div>

          <div className="relative overflow-x-auto">
            <table className="w-full text-body">
              <thead>
                <tr className="bg-selected border-b border-divider text-left">
                  <th className="px-4 py-3 font-semibold text-ink-quiet">Record</th>
                  <th className="px-4 py-3 font-semibold text-ink-quiet">Requested by</th>
                  <th className="px-4 py-3 font-semibold text-ink-quiet">Requested because</th>
                  <th className="px-4 py-3 font-semibold text-ink-quiet">Date</th>
                  <th className="px-4 py-3 font-semibold text-ink-quiet">Status</th>
                  <th className="px-4 py-3 font-semibold text-ink-quiet text-right">
                    {tab === "approved" || tab === "declined" ? "Decided on" : "Action"}
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-divider">
                {requests.map((req) => (
                  <tr key={req.id} className="hover:bg-selected transition-colors">
                    <td className="px-4 py-3">
                      {/* The record may already be soft-deleted. */}
                      <Link
                        to={`/records/${req.record}`}
                        className="break-words text-accent font-medium hover:underline leading-snug"
                      >
                        {req.record_title}
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-ink">{req.requested_by_name ?? "—"}</p>
                      <p className="text-label text-ink-quiet">{req.requested_by_email}</p>
                    </td>
                    <td className="px-4 py-3">
                      {req.reason ? (
                        <p className="whitespace-pre-line break-words text-ink-quiet text-small">{req.reason}</p>
                      ) : (
                        <span className="text-ink-quiet italic text-small">No reason given</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-ink-quiet whitespace-nowrap">
                      {formatDate(req.created_at)}
                    </td>
                    <td className="px-4 py-3">
                      <RequestStatusChip state={req.status} />
                      {req.status === "declined" && <RdcoNoteLine note={req.rdco_note} />}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {req.status === "pending" ? (
                        <div className="flex justify-end gap-2">
                          <Button
                            type="button"
                            size="sm"
                            variant="danger"
                            onClick={() => setApproveTarget(req)}
                          >
                            Approve Deletion
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="ghost"
                            onClick={() => setDeclining(req)}
                          >
                            Decline
                          </Button>
                        </div>
                      ) : (
                        <span className="text-small text-ink-quiet italic">
                          {req.reviewed_at ? formatDate(req.reviewed_at) : "—"}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <LoadMore
            hasMore={read.hasMore}
            error={read.moreError}
            loading={read.loadingMore}
            onLoadMore={read.loadMore}
            className="border-t border-divider px-4 py-3"
          />
        </div>
      )}

      <ConfirmDialog
        open={!!approveTarget}
        title={approveTarget ? `Approve deletion of "${approveTarget.record_title}"?` : ""}
        message={
          approveTarget
            ? `"${approveTarget.record_title}", requested by ${requesterName(approveTarget)}, ` +
              "will be permanently removed. This cannot be undone."
            : ""
        }
        confirmLabel="Approve deletion"
        danger
        focusCancel
        confirming={approving}
        onConfirm={() => void handleApprove()}
        onCancel={() => setApproveTarget(null)}
      />

      {declining && (
        <RdcoNoteDialog
          title="Decline delete request"
          submitLabel="Decline"
          audience="requester"
          requester={requesterName(declining)}
          recordTitle={declining.record_title}
          intro="The record is restored. The requester is told in-app and by email, with your note."
          send={(note) => recordsApi.declineDeleteRequest(declining.id, note)}
          onClose={() => setDeclining(null)}
          onDone={() => {
            // A refusal stays inside the dialog with the note.
            addToast({ type: "success", message: `Deletion of "${declining.record_title}" declined.` });
            setDeclining(null);
            queueCountsChanged();
            loadCounts();
            read.retry();
            tabFocus.focusNext();
          }}
        />
      )}
    </div>
  );
}
