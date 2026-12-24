/**
 * The dialog RDCO writes a required note in when declining, revoking, rejecting or removing. A refusal
 * keeps what was typed beside the server's reason.
 */
import { useId, useState, type FormEvent } from "react";
import { Button, Modal } from "@/components/ui";
import { FieldError } from "@/components/ui/FieldError";
import { LABEL, LOAD_ERROR, fieldClasses } from "@/components/ui/fieldClasses";
import { errorDetail, fieldError } from "@/lib/errorDetail";

/** The server enforces it too (IR-688). */
export const NOTE_MAX_LENGTH = 500;
/** A note on a request, or a reason a Call's Adviser is sent (IR-765). */
const KINDS = {
  note:   { noun: "Note",   maxLength: NOTE_MAX_LENGTH, field: "note" },
  reason: { noun: "Reason", maxLength: 2000,            field: "reason" },
} as const;
export type NoteKind = keyof typeof KINDS;
/** Matches `ReasonSerializer`. */
export const REASON_MAX_LENGTH = KINDS.reason.maxLength;

/** For decisions made before notes existed (IR-688, IR-1099). */
export const NO_NOTE = "No note recorded";

export function RdcoNoteLine({ note }: { note: string }) {
  return (
    <p className="mt-1 text-label break-words">
      <span className="text-ink-quiet">RDCO's note: </span>
      {note
        ? <span className="text-ink-quiet">{note}</span>
        : <span className="text-ink-quiet italic">{NO_NOTE}</span>}
    </p>
  );
}

type Props = {
  title: string;
  submitLabel: string;
  /** Who the note goes to, e.g. "reader": "Note to the reader". */
  audience: string;
  requester: string;
  recordTitle: string;
  intro: string;
  send: (note: string) => Promise<unknown>;
  onClose: () => void;
  onDone: () => void;
  kind?: NoteKind;
  /**
   * Report a failure that isn't about the text as a toast (IR-765): "keep" leaves the dialog open with what
   * was typed, "close" closes it. A refusal of the text always shows under the field.
   */
  onFailure?: (err: unknown) => "keep" | "close";
};

export function RdcoNoteDialog({
  title, submitLabel, audience, requester, recordTitle, intro, send, onClose, onDone,
  kind = "note", onFailure,
}: Props) {
  const { noun, maxLength, field } = KINDS[kind];
  const ids = useId();
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [textError, setTextError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const ready = note.trim() !== "";

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!ready || sending) return;
    setError(null);
    setTextError(null);
    setSending(true);
    try {
      await send(note.trim());
      onDone();
    } catch (err) {
      const aboutText = fieldError(err, field);
      if (onFailure) {
        if (aboutText) setTextError(aboutText);
        else if (onFailure(err) === "close") onClose();
        return;
      }
      setError(aboutText ?? errorDetail(err, "That did not go through. Please try again."));
    } finally {
      setSending(false);
    }
  };

  const formId = `${ids}-form`;
  const noteId = `${ids}-note`;

  return (
    <Modal
      open
      onClose={sending ? () => {} : onClose}
      title={title}
      footer={
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose} disabled={sending}>
            Cancel
          </Button>
          <Button type="submit" form={formId} variant="danger" disabled={!ready} loading={sending}>
            {submitLabel}
          </Button>
        </div>
      }
    >
      <form id={formId} onSubmit={submit} noValidate className="space-y-4">
        <p className="text-sm text-ink-quiet leading-relaxed">
          <span className="font-semibold text-ink">{requester}</span>
          {" · "}
          {recordTitle}. {intro}
        </p>
        <div>
          <label htmlFor={noteId} className={LABEL}>
            {noun} to the {audience}
          </label>
          <textarea
            id={noteId}
            required
            rows={4}
            maxLength={maxLength}
            value={note}
            onChange={(e) => { setNote(e.target.value); setTextError(null); }}
            aria-invalid={textError ? true : undefined}
            aria-describedby={textError ? `${noteId}-error` : `${noteId}-help`}
            className={fieldClasses(Boolean(textError))}
          />
          {textError
            ? <FieldError id={`${noteId}-error`}>{textError}</FieldError>
            : (
              <p id={`${noteId}-help`} className="mt-1 text-small text-ink-quiet">
                The {audience} sees this as you write it. Up to {maxLength.toLocaleString("en")} characters.
              </p>
            )}
        </div>
        {error && (
          <p role="alert" className={LOAD_ERROR}>
            <i className="fas fa-circle-exclamation mt-0.5" aria-hidden />
            {error}
          </p>
        )}
      </form>
    </Modal>
  );
}
