import { useId, useState } from "react";

import { recordsApi } from "@/api/records";
import { Button, Modal } from "@/components/ui";
import { errorDetail } from "@/lib/errorDetail";
import { joinLabels } from "@/lib/utils";
import { useUIStore } from "@/store/ui.store";
import type { NewVersionHint, RecordDetail, ResponseLetterEntry } from "@/types/records";

import { LetterEntries } from "./threads/ResponseLetter";

interface NewVersionDialogProps {
  recordId: number;
  hint: NewVersionHint;
  /** The owner's revised manuscript goes with this version. */
  newManuscript: boolean;
  onClose: () => void;
  /** Submitted: the sentence the page announces. */
  onDone: (outcome: string) => void;
  /** Not submitted after all: the record as a re-read found it, for the page to show. */
  onRefreshed: (record: RecordDetail) => void;
}

const NOT_SUBMITTED = "The new version could not be submitted.";

/** What the page announces once version `number` is in. */
function submittedMessage(number: number): string {
  return `v${number} submitted. The reviewers who asked for changes have been notified.`;
}

/**
 * After a failure the server gave no reason for (IR-1049), the record as it
 * now stands decides what to say: the version may have been saved before the
 * answer failed. The error to show, or `null` when version `number` was saved.
 */
function notSubmittedMessage(record: RecordDetail, number: number): string | null {
  if ((record.versions ?? []).some((version) => version.number >= number)) return null;
  return record.revision?.new_version
    ? `${NOT_SUBMITTED} Please try again.`
    : `${NOT_SUBMITTED} The page now shows where the record stands.`;
}

/**
 * What submitting does, in the words the confirmation uses (IR-273):
 * "IERC will review v3. ITSO's clearance is kept." Both halves come from
 * the server's `revision.new_version`, which applies the resubmission policy,
 * so nothing here decides who reviews again.
 */
export function newVersionSummary(hint: NewVersionHint): string {
  const review = `${joinLabels(hint.rereview)} will review v${hint.number}.`;
  if (hint.kept.length === 0) return review;
  const kept =
    hint.kept.length === 1
      ? `${hint.kept[0]}'s clearance is kept.`
      : `${joinLabels(hint.kept)} keep their clearances.`;
  return `${review} ${kept}`;
}

/**
 * *Submit new version* (ADR-032 §5, IR-273) answers every open revision request at once, and holds *Submit*
 * while a *Must fix* has no response (IR-876). A failure with no reason (5xx, timeout) can arrive after the version
 * was saved, and a retry would be refused, so the dialog re-reads the record first (IR-1049).
 */
export function NewVersionDialog({
  recordId, hint, newManuscript, onClose, onDone, onRefreshed,
}: NewVersionDialogProps) {
  const addToast = useUIStore((s) => s.addToast);
  const [sending, setSending] = useState(false);
  const blockedId = useId();
  const letter = hint.letter ?? [];

  const submit = async () => {
    if (sending) return;
    setSending(true);
    try {
      await recordsApi.submitNewVersion(recordId);
      onDone(submittedMessage(hint.number));
    } catch (err) {
      // A toast, not a line in the dialog, so the confirmation keeps its size.
      const refusal = errorDetail(err, "");
      const message = refusal || (await settleUnexplainedFailure());
      if (message) addToast({ type: "error", persist: true, message });
    } finally {
      setSending(false);
    }
  };

  /**
   * Read the record again and settle the outcome: report the version
   * submitted, or hand the page the record as it stands. Returns the error to
   * show, or `null` when the version went in.
   */
  const settleUnexplainedFailure = async (): Promise<string | null> => {
    let record: RecordDetail;
    let message: string | null;
    try {
      ({ data: record } = await recordsApi.detail(recordId));
      message = notSubmittedMessage(record, hint.number);
    } catch {
      return `The page couldn't confirm whether v${hint.number} was submitted. Reload the page to check before trying again.`;
    }
    if (message) onRefreshed(record);
    else onDone(submittedMessage(hint.number));
    return message;
  };

  return (
    <Modal
      open
      onClose={sending ? () => {} : onClose}
      title="Submit new version"
      sheet
      footer={
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose} disabled={sending}>
            Cancel
          </Button>
          <Button
            type="button"
            onClick={() => void submit()}
            loading={sending}
            disabled={hint.blocked != null}
            aria-describedby={hint.blocked ? blockedId : undefined}
          >
            Submit v{hint.number}
          </Button>
        </div>
      }
    >
      <div className="space-y-4">
        <p className="text-body text-ink font-semibold leading-relaxed">{newVersionSummary(hint)}</p>
        <p className="text-body text-ink-quiet leading-relaxed">
          {newManuscript
            ? "Your revised manuscript and any details you edited go with it."
            : "Your manuscript is unchanged; the details you edited and the documents you uploaded go with it."}{" "}
          Every earlier version stays in the record&rsquo;s history.
        </p>
        {letter.length > 0 && <LetterPreview entries={letter} />}
        {hint.blocked && (
          <p id={blockedId} className="text-body text-accent leading-relaxed">{hint.blocked}</p>
        )}
      </div>
    </Modal>
  );
}

function LetterPreview({ entries }: { entries: ResponseLetterEntry[] }) {
  const headingId = useId();
  return (
    <section aria-labelledby={headingId} className="space-y-2">
      <h3 id={headingId} className="text-body font-semibold text-ink">Response to reviewers</h3>
      <p className="text-small text-ink-quiet">
        Sent with this version, from your answers in Threads. Reviewers read it first.
      </p>
      <LetterEntries entries={entries} />
    </section>
  );
}
