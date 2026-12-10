import { useState } from "react";

import { recordsApi } from "@/api/records";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";
import type { DocumentRequest, RecordDetail } from "@/types/records";

import { errorDetail } from "@/lib/errorDetail";
import { RequestDocumentDialog } from "./RequestDocumentDialog";

interface ReviewerDocumentRequestsProps {
  record: Pick<RecordDetail, "id" | "can_request_document" | "current_holders">;
  /**
   * Whether the viewer takes part in the review, as the capabilities adapter
   * says. The strip is shown only then.
   */
  reviewing: boolean;
  /** Told after a request is made, so the page can re-read. */
  onChanged?: () => void;
  /** Placement on the host page; applied only when there is something to show. */
  className?: string;
}

/** A request still asks something of the party that made it, or is the viewer's own draft. */
export function needsTheRequester(r: DocumentRequest): boolean {
  if (r.state === "draft") return true;
  if (!r.can_manage || r.state === "withdrawn") return false;
  return r.state === "open";
}

/**
 * The reviewer's way to ask for documents, at the top of the Documents tab
 * (IR-262, IR-263; ADR-022 §3.4, §4): one slim strip with **Request
 * documents**, when the API names a party the viewer may ask as
 * (`can_request_document`). A request waits as the viewer's draft, which only
 * they see, until their *Finish review* sends it with *Request changes* or
 * *Comment only* (ADR-022 Amendment 9, IR-1325).
 *
 * The requests themselves are listed by the tab, each once, over the
 * documents they ask for (IR-1403), with `RequestControls` to withdraw an
 * open one or remove a draft. A sent document is supplied, with no Accept or
 * Reject (ADR-022 Amendment 10, IR-1338): if it is the wrong file, the
 * reviewer asks again with a new request.
 *
 * Shown only to a viewer the caller says is reviewing, which comes from the
 * capabilities adapter, never from a role name (IR-411).
 */
export function ReviewerDocumentRequests({
  record,
  reviewing,
  onChanged,
  className,
}: ReviewerDocumentRequestsProps) {
  const [requesting, setRequesting] = useState(false);
  const [requested, setRequested] = useState(false);

  const canRequest = record.can_request_document.length > 0;
  if (!reviewing || !canRequest) return null;

  return (
    <div className={cn("space-y-2", className)}>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 rounded-card border border-divider/70 bg-surface px-4 py-2.5">
        <p className="text-small text-ink-quiet">
          Ask the authors for a document. It goes to them when you finish your
          review.
        </p>
        {/* The maroon primary button with a +, so a reviewer finds it (IR-1399). */}
        <Button
          type="button"
          size="sm"
          onClick={() => {
            setRequested(false);
            setRequesting(true);
          }}
        >
          <i className="fas fa-plus text-2xs" aria-hidden />
          Request documents
        </Button>
      </div>
      {requested && (
        <p role="status" className="text-xs text-ink">
          Added to your review. It is sent when you finish your review with
          Request changes or Comment only.
        </p>
      )}

      {requesting && (
        <RequestDocumentDialog
          recordId={record.id}
          parties={record.can_request_document}
          partyLabels={Object.fromEntries(
            record.current_holders.map((h) => [h.party, h.label]),
          )}
          onClose={() => setRequesting(false)}
          onCreated={() => {
            setRequesting(false);
            setRequested(true);
            onChanged?.();
          }}
        />
      )}
    </div>
  );
}

/**
 * What a reviewer may do to a request their party made (IR-1403): Withdraw an
 * open one, or Remove a draft not sent yet. The Documents tab draws it under
 * the request's heading; who may is the server's `can_manage`.
 */
export function RequestControls({
  request,
  onChanged,
}: {
  request: DocumentRequest;
  onChanged: () => Promise<void>;
}) {
  if (request.state === "open" && request.can_manage) return <Withdraw request={request} onChanged={onChanged} />;
  if (request.state === "draft") return <RemoveDraft request={request} onChanged={onChanged} />;
  return null;
}

function Withdraw({
  request,
  onChanged,
}: {
  request: DocumentRequest;
  onChanged: () => Promise<void>;
}) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const withdraw = async () => {
    setError(null);
    setBusy(true);
    try {
      await recordsApi.withdrawDocumentRequest(request.id);
      await onChanged();
    } catch (err) {
      setError(errorDetail(err, "Could not withdraw the request. Please try again."));
      setBusy(false);
    }
  };

  if (!confirming) {
    return (
      <button
        type="button"
        onClick={() => setConfirming(true)}
        className="mt-2 text-xs font-semibold text-ink-quiet underline underline-offset-2 hover:text-ink"
      >
        Withdraw request
      </button>
    );
  }

  return (
    <div className="mt-2 pt-2 border-t border-divider space-y-2">
      <p className="text-xs text-ink-quiet">
        The owner will no longer be asked for these documents. The request stays in the history.
      </p>
      <div className="flex gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={() => void withdraw()}
          className="px-2.5 py-1 rounded-control bg-action text-action-ink text-xs font-bold hover:bg-action-hover disabled:opacity-60"
        >
          Confirm withdrawal
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => setConfirming(false)}
          className="px-2.5 py-1 rounded-control border border-divider text-xs font-semibold text-ink-quiet hover:bg-selected"
        >
          Keep request
        </button>
      </div>
      {error && (
        <p role="alert" className="text-xs text-accent">
          {error}
        </p>
      )}
    </div>
  );
}

/** Undo a request not sent yet: nobody was asked, so it just goes (Amendment 9). */
function RemoveDraft({
  request,
  onChanged,
}: {
  request: DocumentRequest;
  onChanged: () => Promise<void>;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const remove = async () => {
    setError(null);
    setBusy(true);
    try {
      await recordsApi.withdrawDocumentRequest(request.id);
      await onChanged();
    } catch (err) {
      setError(errorDetail(err, "Could not remove the request. Please try again."));
      setBusy(false);
    }
  };
  const names = request.items.map((i) => i.label).join(", ");
  return (
    <>
      <button
        type="button"
        disabled={busy}
        aria-label={`Remove request for ${names}`}
        onClick={() => void remove()}
        className="mt-2 text-xs font-semibold text-ink-quiet underline underline-offset-2 hover:text-ink disabled:opacity-60"
      >
        Remove
      </button>
      {error && (
        <p role="alert" className="text-xs text-accent">
          {error}
        </p>
      )}
    </>
  );
}
