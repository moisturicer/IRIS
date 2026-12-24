/**
 * What each record type asks for (ADR-063), read once from Guidelines' list so every screen labels a
 * requirement the same way. A slot the guide doesn't list gets no label and no Template.
 */
import {
  guidelinesApi, type GuidelineRecordType, type GuidelineRequirement, type SharedTemplate,
} from "@/api/guidelines";
import { useApiRead } from "@/hooks/useApiRead";
import { FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";

import { TemplateDownload } from "./TemplateDownload";

/** Anything else is a failed read (CODING_STANDARDS F1). */
export function isGuidelines(data: unknown): data is GuidelineRecordType[] {
  return Array.isArray(data) && data.every(
    (rt) => rt && typeof rt.id === "number" && typeof rt.name === "string"
      && rt.manuscript && Array.isArray(rt.requirements),
  );
}

export function isSharedList(data: unknown): data is SharedTemplate[] {
  return Array.isArray(data) && data.every(
    (t) => t && typeof t.id === "number" && typeof t.title === "string" && t.shared_by
      && typeof t.shared_by.name === "string",
  );
}

export interface RequirementGuide {
  /** By id (Publish) or by name (a record's detail). */
  recordType: (which: { id?: number | null; name?: string | null }) => GuidelineRecordType | null;
  /** Null for a slot RDCO doesn't list. */
  requirement: (slotId: number | null | undefined) => GuidelineRequirement | null;
}

export type RequirementGuideRead =
  | { status: "loading"; guide: null; retry: () => void }
  | { status: "failed"; guide: null; retry: () => void }
  | { status: "ready"; guide: RequirementGuide; retry: () => void };

export function guideFrom(types: GuidelineRecordType[]): RequirementGuide {
  const bySlot = new Map(types.flatMap((rt) => rt.requirements.map((req) => [req.id, req] as const)));
  return {
    recordType: ({ id, name }) =>
      types.find((rt) => (id != null ? rt.id === id : name != null && rt.name === name)) ?? null,
    requirement: (slotId) => (slotId == null ? null : bySlot.get(slotId) ?? null),
  };
}

export function useRequirementGuide(): RequirementGuideRead {
  const read = useApiRead((signal) => guidelinesApi.list({ signal }).then((r) => r.data), []);
  if (read.status === "loading") return { status: "loading", guide: null, retry: read.retry };
  if (read.status !== "ready" || !isGuidelines(read.data)) return { status: "failed", guide: null, retry: read.retry };
  return { status: "ready", guide: guideFrom(read.data), retry: read.retry };
}

export function ManuscriptTemplate({ recordType }: { recordType: GuidelineRecordType | null }) {
  const fileName = recordType?.manuscript.template_name;
  if (!recordType || !fileName) return null;
  return (
    <TemplateDownload
      fileName={fileName}
      label={`Download the Manuscript Template, ${fileName}`}
      download={() => guidelinesApi.downloadManuscriptTemplate(recordType.id)}
    />
  );
}

export function RequirementTemplate({ requirement }: { requirement: GuidelineRequirement | null }) {
  if (!requirement?.template_name) return null;
  return (
    <TemplateDownload
      fileName={requirement.template_name}
      label={`Download the ${requirement.name} Template, ${requirement.template_name}`}
      download={() => guidelinesApi.downloadRequirementTemplate(requirement.id)}
    />
  );
}

/** Said when the guide didn't load (F1: show what still works, say what didn't). */
export function GuideUnavailable({ read, what = "The Required and Optional labels and the Templates" }: {
  read: RequirementGuideRead;
  what?: string;
}) {
  if (read.status !== "failed") return null;
  return (
    <p className="text-small text-ink-quiet">
      {what} didn't load.{" "}
      <button type="button" onClick={read.retry} className={cn("rounded-control font-semibold text-accent underline", FOCUS_RING)}>
        Try again
      </button>
    </p>
  );
}
