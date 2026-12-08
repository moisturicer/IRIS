/**
 * RDCO's Publication Entries (IR-1387, ADR-076): "Also published in" entries
 * owners added, or changed, waiting for RDCO beside Download and Delete
 * requests. Approving makes the entry, or the change, public. Declining needs
 * a reason; the owners see it and are told in-app. A declined change leaves
 * the approved version as it was.
 *
 *   GET  /records/publication-entries/                 the waiting list
 *   POST /records/publication-entries/<id>/approve/
 *   POST /records/publication-entries/<id>/decline/    {reason}
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { doiHref, publicationEntriesApi, type EntryShown, type QueuedEntry } from "@/api/publicationEntries";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { EmptyState } from "@/components/shared/EmptyState";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { errorDetail } from "@/lib/errorDetail";
import { formatDate } from "@/lib/utils";
import { useUIStore } from "@/store/ui.store";

import { RdcoNoteDialog } from "./RdcoNoteDialog";

function Details({ entry }: { entry: EntryShown }) {
  return (
    <>
      <span className="font-semibold text-ink">{entry.venue}</span>
      <span className="text-ink-quiet"> · {[entry.kind_label, entry.year, entry.level_label].filter(Boolean).join(" · ")}</span>
      <span className="mt-1 flex flex-wrap gap-x-3 text-xs">
        {entry.doi && (
          <a href={doiHref(entry.doi)} target="_blank" rel="noreferrer" className="text-link underline [overflow-wrap:anywhere]">
            DOI {entry.doi}
          </a>
        )}
        {entry.url && (
          <a href={entry.url} target="_blank" rel="noreferrer" className="text-link underline [overflow-wrap:anywhere]">
            {entry.url}
          </a>
        )}
      </span>
    </>
  );
}

export default function PublicationEntriesPage() {
  const addToast = useUIStore((s) => s.addToast);
  const [entries, setEntries] = useState<QueuedEntry[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [approving, setApproving] = useState<number | null>(null);
  const [declining, setDeclining] = useState<QueuedEntry | null>(null);

  const load = useCallback((signal?: AbortSignal) => {
    setFailed(false);
    publicationEntriesApi.queue({ signal })
      .then(({ data }) => setEntries(data))
      .catch(() => { if (!signal?.aborted) setFailed(true); });
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const approve = async (entry: QueuedEntry) => {
    setApproving(entry.id);
    try {
      await publicationEntriesApi.approve(entry.id);
      addToast({ type: "success", message: `"${(entry.proposed ?? entry).venue}" is public on "${entry.record.title}".` });
      load();
    } catch (err) {
      addToast({ type: "error", message: errorDetail(err, "The entry couldn't be approved. Try again.") });
    } finally {
      setApproving(null);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Publication entries"
        description="Where owners say their papers were also published. Approve to show it on the paper, or decline with a reason."
      />
      {failed && <LoadFailedAlert message="The publication entries couldn't be loaded." onRetry={() => load()} />}
      {!failed && entries === null && <Spinner label="Loading publication entries" />}
      {entries && entries.length === 0 && (
        <EmptyState title="Nothing waiting" message="New entries and changes owners send appear here." />
      )}
      {entries && entries.length > 0 && (
        <ul className="space-y-3">
          {entries.map((entry) => (
            <li key={entry.id} className="bg-surface ring-1 ring-divider rounded-card p-5 shadow-card space-y-2">
              <p className="text-sm">
                <Link to={`/records/${entry.record.id}`} className="font-semibold text-link underline">
                  {entry.record.title}
                </Link>
              </p>
              <p className="text-xs text-ink-quiet">
                {entry.proposed ? "A change to an approved entry" : "A new entry"}
                {entry.added_by ? ` from ${entry.added_by}` : ""}, added {formatDate(entry.created_at)}
              </p>
              {entry.proposed ? (
                <div className="grid gap-2 text-sm sm:grid-cols-2">
                  <p><span className="block text-xs text-ink-quiet">Public now</span><Details entry={entry} /></p>
                  <p><span className="block text-xs text-ink-quiet">Changed to</span><Details entry={entry.proposed} /></p>
                </div>
              ) : (
                <p className="text-sm"><Details entry={entry} /></p>
              )}
              <div className="flex gap-2">
                <Button type="button" loading={approving === entry.id} onClick={() => void approve(entry)}
                  aria-label={`Approve ${(entry.proposed ?? entry).venue}`}>
                  Approve
                </Button>
                <Button type="button" variant="outline" onClick={() => setDeclining(entry)}
                  aria-label={`Decline ${(entry.proposed ?? entry).venue}`}>
                  Decline
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}
      {declining && (
        <RdcoNoteDialog
          kind="reason"
          title={declining.proposed ? "Decline this change" : "Decline this entry"}
          submitLabel="Decline"
          audience="owners"
          requester={declining.added_by ?? "the owners"}
          recordTitle={declining.record.title}
          intro={declining.proposed
            ? "The approved version stays on the paper. The owners see your reason and are told in-app."
            : "The entry stays off the paper. The owners see your reason and are told in-app."}
          send={(reason) => publicationEntriesApi.decline(declining.id, reason)}
          onClose={() => setDeclining(null)}
          onDone={() => {
            addToast({ type: "success", message: `"${(declining.proposed ?? declining).venue}" declined.` });
            setDeclining(null);
            load();
          }}
        />
      )}
    </div>
  );
}
