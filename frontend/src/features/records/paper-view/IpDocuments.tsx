/**
 * A paper's IP filing on Paper View (IR-1356, ADR-077): each IP document the
 * paper's type asks for, and where its application stands.
 *
 * Shown to whoever reads the paper's documents (`read_ip_documents`): its
 * owners, its Adviser and the offices. ITSO (`set_ip_status`) moves a sent
 * document through For Application, Reviewed, Filed, Approved or Disapproved;
 * a document with no file sent can't take a status. The public sees none of
 * this, only the kinds Filed or Approved, as the paper's IP label.
 *
 *   GET /records/<id>/ip-documents/
 *   PUT /records/<id>/ip-documents/<slot>/ {state}
 */
import { useCallback, useEffect, useId, useState } from "react";

import { recordsApi } from "@/api/records";
import { Select } from "@/components/ui/Select";
import { capabilitiesFor } from "@/features/records/capabilities";
import { errorDetail, fieldError } from "@/lib/errorDetail";
import {
  IP_FILING_LABELS, type IpDocument, type IpFiling, type RecordDetail,
} from "@/types/records";

import { SectionHeading } from "./headings";

const FILINGS = Object.entries(IP_FILING_LABELS) as [IpFiling, string][];

interface Props {
  record: Pick<RecordDetail, "id" | "capabilities">;
  /** After ITSO's change: the paper's public label may have changed. */
  onChanged?: () => void;
}

export function IpDocuments({ record, onChanged }: Props) {
  const headingId = useId();
  const can = capabilitiesFor(record);
  const reads = can.has("read_ip_documents");
  const sets = can.has("set_ip_status");
  const [documents, setDocuments] = useState<IpDocument[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [saving, setSaving] = useState<number | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback((signal?: AbortSignal) => {
    recordsApi.ipDocuments(record.id, { signal })
      .then(({ data }) => { setDocuments(data); setFailed(false); })
      .catch(() => { if (!signal?.aborted) setFailed(true); });
  }, [record.id]);
  useEffect(() => {
    if (!reads) return undefined;
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [reads, load]);

  if (!reads || (documents && documents.length === 0)) return null;

  const move = async (doc: IpDocument, state: IpFiling) => {
    setSaving(doc.slot);
    setNotice(null);
    setError(null);
    try {
      const { data } = await recordsApi.setIpStatus(record.id, doc.slot, state);
      setDocuments((all) => all?.map((d) => (d.slot === data.slot ? data : d)) ?? null);
      setNotice(`${doc.name} is now ${data.state_label}.`);
      onChanged?.();
    } catch (err) {
      setError(fieldError(err, "state") ?? errorDetail(err, "The status wasn't saved. Try again."));
    } finally {
      setSaving(null);
    }
  };

  return (
    <section aria-labelledby={headingId} className="bg-surface border border-divider/70 rounded-card p-5 space-y-3">
      <SectionHeading id={headingId}>IP filing</SectionHeading>
      <p className="text-xs text-ink-quiet">
        Where each IP application stands, as ITSO records it. Only the paper&apos;s owners, its Adviser and the
        offices see this; readers see an IP kind only once its document is Filed or Approved.
      </p>
      {failed && <p role="alert" className="text-small text-accent">The IP filing couldn&apos;t be loaded.</p>}
      {documents && (
        <ul className="divide-y divide-divider">
          {documents.map((doc) => (
            <li key={doc.slot} className="flex flex-wrap items-center justify-between gap-3 py-2.5">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-ink [overflow-wrap:anywhere]">{doc.name}</p>
                <p className="text-xs text-ink-quiet">
                  {doc.kind_label} · {doc.sent ? (doc.state_label ?? "No status yet") : "Not sent yet"}
                </p>
              </div>
              {sets && doc.sent && (
                <Select
                  aria-label={`Status of ${doc.name}`}
                  value={doc.state ?? ""}
                  disabled={saving === doc.slot}
                  onChange={(event) => {
                    if (event.target.value) void move(doc, event.target.value as IpFiling);
                  }}
                  className="min-w-0 max-w-full"
                >
                  {doc.state === null && <option value="">Choose a status</option>}
                  {FILINGS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                </Select>
              )}
            </li>
          ))}
        </ul>
      )}
      {error && <p role="alert" className="text-small text-accent">{error}</p>}
      {notice && <p role="status" className="text-xs text-ink-quiet">{notice}</p>}
    </section>
  );
}
