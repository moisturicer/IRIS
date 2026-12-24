import { useId, useState } from "react";

import { recordsApi } from "@/api/records";
import { Button } from "@/components/ui/Button";
import { capabilitiesFor } from "@/features/records/capabilities";
import { errorDetail } from "@/lib/errorDetail";
import type { RecordDetail } from "@/types/records";

import { RailHeading } from "./headings";

interface DiscoverableCardProps {
  record: Pick<RecordDetail, "id" | "capabilities" | "proposal_visibility" | "visibility_consent">;
  onChanged: () => Promise<void> | void;
}

/**
 * An owner's Discoverable setting on their Proposal's page (IR-1459). Edit
 * details opens only for a revision, and an owner may stop sharing at any time
 * in review (ADR-032 §8), so the setting is here too.
 */
export function DiscoverableCard({ record, onChanged }: DiscoverableCardProps) {
  const headingId = useId();
  const consentId = useId();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!capabilitiesFor(record).has("set_visibility") || !record.visibility_consent) return null;
  const on = record.proposal_visibility === "discoverable";

  const change = async () => {
    setSaving(true);
    setError(null);
    try {
      await recordsApi.setVisibility(record.id, on ? "private" : "discoverable");
      await onChanged();
    } catch (err) {
      setError(errorDetail(err, "This couldn't be changed. Try again."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <section aria-labelledby={headingId} className="space-y-3 rounded-card bg-surface p-5 shadow-card ring-1 ring-divider">
      <RailHeading id={headingId}>Who can find it</RailHeading>
      <p role="status" className="text-sm font-bold text-ink">
        {on ? "Discoverable: other IRIS users can find it" : "Private: other IRIS users can't find it"}
      </p>
      <div>
        <p className="text-xs font-semibold text-ink-quiet">{on ? "What you agreed to" : "If you make it Discoverable"}</p>
        <p id={consentId} className="mt-1 text-xs text-ink-quiet">{record.visibility_consent}</p>
      </div>
      <Button type="button" variant="outline" className="min-h-11" loading={saving} aria-describedby={on ? undefined : consentId}
        onClick={() => void change()}>
        {on ? "Make private" : "Make Discoverable"}
      </Button>
      {error && <p role="alert" className="text-small text-accent">{error}</p>}
    </section>
  );
}
