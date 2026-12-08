import { useCallback, useEffect, useId, useRef, useState, type FormEvent } from "react";

import { myTemplatesApi, type MyTemplate } from "@/api/myTemplates";
import { recordsApi } from "@/api/records";
import { FieldLabel } from "@/components/ui/FieldLabel";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { useDialogFocus } from "@/hooks/useDialogFocus";
import type { DocumentRequestItemInput, DocumentRequestSlot, Party } from "@/types/records";

import { errorDetail } from "@/lib/errorDetail";

interface RequestDocumentDialogProps {
  recordId: number;
  /** The parties the reviewer may ask as -- `can_request_document`. Non-empty. */
  parties: Party[];
  /** Display names for those parties, as the server words them. */
  partyLabels: Partial<Record<Party, string>>;
  onClose: () => void;
  onCreated: () => void;
}

/**
 * Ask the owner for specific documents without a resubmission (IR-262,
 * ADR-022).
 *
 * The picklist is the record type's upload slots, from the server; "Other" is
 * free text for anything the list lacks. Nothing about the record's status or
 * clearances changes, and the dialog says so, because a reviewer used to
 * "Request Revision" for this would otherwise expect it to.
 *
 * Each chosen document may carry the asker's own Template (IR-1381): a file,
 * or for an Adviser one of their My Templates. It is saved with the request,
 * and the item keeps its own copy.
 */
export function RequestDocumentDialog({
  recordId,
  parties,
  partyLabels,
  onClose,
  onCreated,
}: RequestDocumentDialogProps) {
  const ids = useId();
  const titleId = `${ids}-title`;
  const [slots, setSlots] = useState<DocumentRequestSlot[] | null>(null);
  const [slotsFailed, setSlotsFailed] = useState<string | null>(null);
  const [chosen, setChosen] = useState<Set<number>>(new Set());
  const [other, setOther] = useState("");
  const [message, setMessage] = useState("");
  const [party, setParty] = useState<Party>(parties[0]);
  const [error, setError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  // Each chosen document's Template, keyed "slot:<id>" or "other" (IR-1381).
  const [templates, setTemplates] = useState<Map<string, Choice>>(new Map());
  const [mine, setMine] = useState<MyTemplate[]>([]);

  useEffect(() => {
    let cancelled = false;
    recordsApi
      .documentRequestSlots(recordId)
      .then(({ data }) => {
        if (!cancelled) setSlots(data);
      })
      .catch((error: unknown) => {
        if (!cancelled) setSlotsFailed(errorDetail(error, "Could not load this record type's documents. Name what you need under Other."));
      });
    return () => {
      cancelled = true;
    };
  }, [recordId]);

  // Only an Adviser keeps My Templates; for anyone else the list stays empty
  // and the picker never shows. A failed read just leaves the file choice.
  const asAdviser = parties.includes("adviser");
  useEffect(() => {
    if (!asAdviser) return;
    const controller = new AbortController();
    myTemplatesApi.list({ signal: controller.signal })
      .then(({ data }) => setMine(data))
      .catch(() => undefined);
    return () => controller.abort();
  }, [asAdviser]);

  const choose = (key: string, choice: Choice | null) =>
    setTemplates((prev) => {
      const next = new Map(prev);
      if (choice) next.set(key, choice);
      else next.delete(key);
      return next;
    });

  // The documents chosen so far, in the order they are sent.
  const wanted: { key: string; name: string }[] = [
    ...(slots ?? []).filter((s) => chosen.has(s.id)).map((s) => ({ key: `slot:${s.id}`, name: s.name })),
    ...(other.trim() ? [{ key: "other", name: other.trim() }] : []),
  ];

  // Escape, focus in, Tab kept inside, focus back to the opener (IR-158) —
  // the same hook as `Modal`. Escape still does nothing while sending.
  const panelRef = useRef<HTMLDivElement>(null);
  const closeUnlessSending = useCallback(() => {
    if (!sending) onClose();
  }, [onClose, sending]);
  useDialogFocus(true, panelRef, closeUnlessSending);

  const toggle = (id: number) =>
    setChosen((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    // Picklist order, not click order, so the owner reads them as listed.
    const files = new Map<number, File>();
    const items: DocumentRequestItemInput[] = wanted.map(({ key }, index) => {
      const item: DocumentRequestItemInput = key === "other"
        ? { label: other.trim() } : { slot: Number(key.slice("slot:".length)) };
      const choice = templates.get(key);
      if (choice?.kind === "file") files.set(index, choice.file);
      if (choice?.kind === "mine") item.my_template = choice.id;
      return item;
    });
    if (items.length === 0) {
      setError("Choose at least one document, or name one under Other.");
      return;
    }
    if (!message.trim()) {
      setError("Tell the owner why you need these documents.");
      return;
    }
    setSending(true);
    try {
      await recordsApi.createDocumentRequest(recordId, {
        message: message.trim(),
        items,
        ...(parties.length > 1 ? { party } : {}),
      // A request with no file goes as JSON, exactly as before (IR-1381).
      }, ...(files.size > 0 ? [files] : []));
      onCreated();
    } catch (err) {
      setError(errorDetail(err, "Something went wrong. Please try again."));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div
        ref={panelRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="bg-surface rounded-dialog shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto outline-none"
      >
        <form onSubmit={submit} noValidate className="p-6 space-y-4">
          <div>
            <h2 id={titleId} className="text-md font-bold text-ink">
              Request documents
            </h2>
            <p className="text-xs text-ink-quiet mt-1 leading-relaxed">
              Added to your review, not sent yet. The owner is asked for these when you finish
              your review with Request changes or Comment only. The record stays in review and no
              clearance changes.
            </p>
          </div>

          {parties.length > 1 && (
            <Select
              id={`${ids}-party`}
              label="Asking as"
              value={party}
              onChange={(e) => setParty(e.target.value as Party)}
            >
              {parties.map((p) => (
                <option key={p} value={p}>
                  {partyLabels[p] ?? p}
                </option>
              ))}
            </Select>
          )}

          <fieldset>
            <legend className="text-xs font-semibold text-ink-quiet mb-1.5">Documents</legend>
            {slotsFailed ? (
              <p className="text-xs text-ink-quiet">
                {slotsFailed}
              </p>
            ) : slots === null ? (
              <div aria-hidden className="space-y-2">
                {[0, 1, 2].map((i) => (
                  <div key={i} className="h-4 rounded-control bg-selected animate-pulse" />
                ))}
              </div>
            ) : slots.length === 0 ? (
              <p className="text-xs text-ink-quiet">
                This record type lists no documents. Name what you need under Other.
              </p>
            ) : (
              <ul className="max-h-48 overflow-y-auto space-y-1 pr-1">
                {slots.map((s) => (
                  <li key={s.id}>
                    <label className="flex items-center gap-2 text-sm text-ink py-0.5 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={chosen.has(s.id)}
                        onChange={() => toggle(s.id)}
                        className="accent-accent"
                      />
                      {s.name}
                    </label>
                  </li>
                ))}
              </ul>
            )}
            <div className="mt-3">
              <Input
                id={`${ids}-other`}
                label="Other document"
                optional
                type="text"
                value={other}
                maxLength={200}
                onChange={(e) => setOther(e.target.value)}
                placeholder="e.g. Rescanned consent form"
              />
            </div>
          </fieldset>

          {wanted.length > 0 && (
            <fieldset>
              <legend className="text-xs font-semibold text-ink-quiet mb-1.5">Templates (optional)</legend>
              <p className="text-xs text-ink-quiet mb-2">
                A form for the owner to fill in. It replaces RDCO's template for this request only.
              </p>
              <ul className="space-y-3">
                {wanted.map(({ key, name }) => (
                  <TemplateChoice
                    key={key}
                    id={`${ids}-${key}`}
                    name={name}
                    choice={templates.get(key) ?? null}
                    mine={mine}
                    onChange={(choice) => choose(key, choice)}
                  />
                ))}
              </ul>
            </fieldset>
          )}

          <div className="flex flex-col gap-1">
            <FieldLabel htmlFor={`${ids}-message`} label="Message to the owner" />
            <textarea
              id={`${ids}-message`}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              rows={3}
              aria-required
              placeholder="Why you need these, and anything they should check first."
              className="w-full border border-field rounded-control p-3 text-sm resize-y focus:outline-none focus:border-accent"
            />
          </div>

          {error && (
            <p role="alert" className="text-xs text-accent">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-1">
            <button
              type="button"
              onClick={onClose}
              disabled={sending}
              className="px-4 py-2 rounded-control border border-divider text-sm font-semibold text-ink-quiet hover:bg-selected disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={sending}
              className="px-4 py-2 rounded-control bg-action text-action-ink text-sm font-bold hover:bg-action-hover disabled:opacity-60"
            >
              {sending ? "Adding…" : "Add to review"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

/** A file sent with the request, or one of the asker's My Templates (IR-1381). */
type Choice = { kind: "file"; file: File } | { kind: "mine"; id: number };

/** What a Template may be, as the server's `template_files` checks it. */
const TEMPLATE_TYPES = ".pdf,.doc,.docx,.odt,.xls,.xlsx,.ods,.png,.jpg,.jpeg";

function TemplateChoice({ id, name, choice, mine, onChange }: {
  id: string;
  name: string;
  choice: Choice | null;
  mine: MyTemplate[];
  onChange: (choice: Choice | null) => void;
}) {
  return (
    <li className="space-y-1.5">
      <p className="text-sm font-semibold text-ink break-words">{name}</p>
      {choice?.kind === "file" ? (
        <div className="flex flex-wrap items-center gap-2 text-xs text-ink">
          <span className="break-all">{choice.file.name}</span>
          <button type="button" onClick={() => onChange(null)} aria-label={`Remove the template for ${name}`}
            className="font-semibold text-accent underline underline-offset-2">
            Remove
          </button>
        </div>
      ) : (
        <label htmlFor={`${id}-file`} className="block text-xs text-ink-quiet">
          Template file for {name}
          <input
            id={`${id}-file`}
            type="file"
            accept={TEMPLATE_TYPES}
            className="mt-1 block w-full text-xs"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) onChange({ kind: "file", file });
            }}
          />
        </label>
      )}
      {mine.length > 0 && choice?.kind !== "file" && (
        <Select
          id={`${id}-mine`}
          label={`Or one of My Templates for ${name}`}
          value={choice?.kind === "mine" ? String(choice.id) : ""}
          onChange={(e) => onChange(e.target.value ? { kind: "mine", id: Number(e.target.value) } : null)}
        >
          <option value="">None</option>
          {mine.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
        </Select>
      )}
    </li>
  );
}
