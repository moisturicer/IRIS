import { useState } from "react";

import { unilinkApi } from "@/api/unilink";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { Button } from "@/components/ui/Button";
import { failureMessage } from "@/lib/readFailure";
import type { Submission, SubmissionRow } from "@/types/unilink";

import { submissionName } from "./words";

/** Deletes one submission, after asking. `iconOnly` is for a row in the list. */
export function DeleteSubmission({ item, onDeleted, iconOnly = false }: {
  item: SubmissionRow | Submission;
  onDeleted: () => void;
  iconOnly?: boolean;
}) {
  const [asking, setAsking] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const remove = async () => {
    setDeleting(true);
    setError(null);
    try {
      await unilinkApi.remove(item.id);
    } catch (err) {
      // Already gone, from another tab, is what was asked for.
      if ((err as { response?: { status?: number } }).response?.status !== 404) {
        setError(failureMessage(err, { lead: "It wasn't deleted." }));
        setDeleting(false);
        return;
      }
    }
    setAsking(false);
    setDeleting(false);
    onDeleted();
  };

  return (
    <>
      {iconOnly ? (
        <Button type="button" variant="ghost" size="icon" aria-label={`Delete ${submissionName(item)}`} onClick={() => setAsking(true)}>
          <i className="fas fa-trash-can" aria-hidden />
        </Button>
      ) : (
        <Button type="button" variant="ghost" onClick={() => setAsking(true)}>
          <i className="fas fa-trash-can text-small" aria-hidden />
          <span className="sr-only reading-split:not-sr-only">Delete</span>
        </Button>
      )}
      <ConfirmDialog
        open={asking}
        title="Delete this search?"
        message={item.kind === "proposal"
          ? "It leaves your searches. The proposal itself stays in IRIS."
          : "What you wrote and everything found for it are deleted. This can't be undone."}
        confirmLabel="Delete"
        danger
        confirming={deleting}
        error={error}
        onConfirm={() => void remove()}
        onCancel={() => { setAsking(false); setError(null); }}
      />
    </>
  );
}
