/**
 * "Also published in" on Paper View (IR-1387, ADR-076): the journals,
 * proceedings and repositories a paper also appeared in.
 *
 * Anyone reading the paper sees the entries RDCO approved, with the DOI and
 * link to follow. Its owners also see their entries still waiting for RDCO, or
 * declined with RDCO's reason, and add, change or remove them; RDCO may change
 * or remove any. Who may do what comes from `capabilities`, never a role name.
 * The section is left out when there is nothing to show and nothing to add.
 */
import { useCallback, useEffect, useId, useState, type FormEvent } from "react";

import {
  KIND_LABELS, LEVEL_LABELS, doiHref, publicationEntriesApi,
  type EntryFields, type EntryKind, type EntryLevel, type EntryShown, type PublicationEntry,
} from "@/api/publicationEntries";
import { Button, Input, Modal, Select } from "@/components/ui";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { capabilitiesFor } from "@/features/records/capabilities";
import { errorDetail } from "@/lib/errorDetail";
import type { RecordDetail } from "@/types/records";

import { RailHeading } from "./headings";

const BLANK: EntryFields = { kind: "journal", venue: "", year: new Date().getFullYear(), doi: "", url: "", level: "" };

function Where({ entry }: { entry: EntryShown }) {
  return (
    <>
      <p className="text-sm font-bold text-ink [overflow-wrap:anywhere]">{entry.venue}</p>
      <p className="text-xs text-ink-quiet">
        {[entry.kind_label, entry.year, entry.level_label].filter(Boolean).join(" · ")}
      </p>
      <p className="mt-1 flex flex-wrap gap-x-3 text-xs">
        {entry.doi && (
          <a href={doiHref(entry.doi)} target="_blank" rel="noreferrer" className="text-link underline [overflow-wrap:anywhere]">
            DOI {entry.doi}
          </a>
        )}
        {entry.url && (
          <a href={entry.url} target="_blank" rel="noreferrer" className="text-link underline"
            aria-label={`Open link to ${entry.venue}`}>
            Open link
          </a>
        )}
      </p>
    </>
  );
}

/** Where an owner's or RDCO's entry stands, in words. */
function Standing({ entry }: { entry: PublicationEntry }) {
  if (entry.proposed) {
    return <p className="text-xs text-ink-quiet">Your change is waiting for RDCO; this version stays public until then.</p>;
  }
  if (entry.state === "waiting") return <p className="text-xs text-ink-quiet">Waiting for RDCO. Only the paper's owners see it.</p>;
  if (entry.state === "declined") {
    return <p className="text-xs text-accent">Declined by RDCO: {entry.decline_reason}</p>;
  }
  if (entry.decline_reason) {
    return <p className="text-xs text-ink-quiet">RDCO declined your last change: {entry.decline_reason}</p>;
  }
  return null;
}

export function EntryDialog({
  title, initial, submitLabel, intro, send, onClose, onDone,
}: {
  title: string;
  initial: EntryFields;
  submitLabel: string;
  intro: string;
  send: (fields: EntryFields) => Promise<unknown>;
  onClose: () => void;
  onDone: () => void;
}) {
  const [fields, setFields] = useState<EntryFields>(initial);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const introId = useId();
  const set = <K extends keyof EntryFields>(key: K, value: EntryFields[K]) => setFields((f) => ({ ...f, [key]: value }));

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await send(fields);
      onDone();
    } catch (err) {
      setError(errorDetail(err, "The entry couldn't be saved. Try again."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open onClose={onClose} title={title} size="md" describedBy={introId}>
      <form onSubmit={(event) => void submit(event)} className="space-y-4">
        <p id={introId} className="text-sm text-ink-quiet">{intro}</p>
        <Select label="Kind" value={fields.kind} onChange={(e) => set("kind", e.target.value as EntryKind)}>
          {Object.entries(KIND_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </Select>
        <Input label="Where it was published" hint="The journal, conference or repository, e.g. ACM Digital Library"
          value={fields.venue} maxLength={300} required onChange={(e) => set("venue", e.target.value)} />
        <Input label="Year" type="number" inputMode="numeric" value={String(fields.year)} required
          onChange={(e) => set("year", Number(e.target.value))} />
        <Input label="DOI" hint="Give a DOI, a link, or both" value={fields.doi} maxLength={200}
          onChange={(e) => set("doi", e.target.value)} />
        <Input label="Link" type="url" value={fields.url} maxLength={500} onChange={(e) => set("url", e.target.value)} />
        <Select label="Level (optional)" value={fields.level} onChange={(e) => set("level", e.target.value as EntryLevel)}>
          <option value="">Not given</option>
          {Object.entries(LEVEL_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </Select>
        {error && <p role="alert" className="text-small text-accent">{error}</p>}
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          <Button type="submit" loading={saving}>{submitLabel}</Button>
        </div>
      </form>
    </Modal>
  );
}

export const fieldsOf = (entry: EntryShown): EntryFields => ({
  kind: entry.kind, venue: entry.venue, year: entry.year, doi: entry.doi, url: entry.url, level: entry.level,
});

interface Props {
  record: Pick<RecordDetail, "id" | "capabilities">;
}

export function AlsoPublishedIn({ record }: Props) {
  const headingId = useId();
  const can = capabilitiesFor(record);
  const owner = can.has("add_publication_entry");
  const rdco = can.has("manage_publication_entries");
  const [entries, setEntries] = useState<PublicationEntry[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [editing, setEditing] = useState<PublicationEntry | "new" | null>(null);
  const [removing, setRemoving] = useState<PublicationEntry | null>(null);
  const [removeError, setRemoveError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback((signal?: AbortSignal) => {
    publicationEntriesApi.list(record.id, { signal })
      .then(({ data }) => { setEntries(data); setFailed(false); })
      .catch(() => { if (!signal?.aborted) setFailed(true); });
  }, [record.id]);
  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const manages = owner || rdco;
  if (!manages && (!entries || entries.length === 0)) return null;

  const remove = async () => {
    if (!removing) return;
    try {
      await publicationEntriesApi.remove(removing.id);
      setRemoving(null);
      setNotice(`"${removing.venue}" removed.`);
      load();
    } catch (err) {
      setRemoveError(errorDetail(err, "The entry couldn't be removed. Try again."));
    }
  };

  return (
    <section aria-labelledby={headingId} className="bg-surface ring-1 ring-divider rounded-card p-5 shadow-card space-y-3">
      <RailHeading id={headingId}>Also published in</RailHeading>
      {failed && <p role="alert" className="text-small text-accent">Where else it was published couldn't be loaded.</p>}
      {entries && entries.length === 0 && (
        <p className="text-xs text-ink-quiet">
          Published this paper somewhere else too, like a journal or ACM? Add it, and RDCO checks it before it shows here.
        </p>
      )}
      {entries && entries.length > 0 && (
        <ul className="space-y-3">
          {entries.map((entry) => (
            <li key={entry.id} className="space-y-1">
              <Where entry={entry} />
              {manages && <Standing entry={entry} />}
              {manages && (
                <div className="flex gap-3 text-xs">
                  <button type="button" className="text-link underline" aria-label={`Edit ${entry.venue}`}
                    onClick={() => { setNotice(null); setEditing(entry); }}>
                    Edit
                  </button>
                  <button type="button" className="text-link underline" aria-label={`Remove ${entry.venue}`}
                    onClick={() => { setRemoveError(null); setRemoving(entry); }}>
                    Remove
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      {owner && (
        <Button type="button" variant="outline" className="min-h-11" onClick={() => { setNotice(null); setEditing("new"); }}>
          Add where it was published
        </Button>
      )}
      {notice && <p role="status" className="text-xs text-ink-quiet">{notice}</p>}

      {editing && (
        <EntryDialog
          title={editing === "new" ? "Add where it was published" : "Edit where it was published"}
          initial={editing === "new" ? BLANK : fieldsOf(editing.proposed ?? editing)}
          submitLabel={editing === "new" ? "Send to RDCO" : rdco && !owner ? "Save" : "Send to RDCO"}
          intro={rdco && !owner
            ? "Your change is public at once."
            : "RDCO checks it before anyone else sees it. A change to an approved entry stays private until RDCO approves it."}
          send={(fields) => editing === "new"
            ? publicationEntriesApi.add(record.id, fields)
            : publicationEntriesApi.edit(editing.id, fields)}
          onClose={() => setEditing(null)}
          onDone={() => {
            setNotice(rdco && !owner ? "Saved." : "Sent to RDCO.");
            setEditing(null);
            load();
          }}
        />
      )}
      <ConfirmDialog
        open={removing !== null}
        title="Remove this entry?"
        message={removing ? `"${removing.venue}" is removed from this paper at once.` : ""}
        confirmLabel="Remove"
        danger
        error={removeError}
        onConfirm={() => void remove()}
        onCancel={() => setRemoving(null)}
      />
    </section>
  );
}
