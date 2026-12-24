/** The requester's own file where they gave one, else RDCO's Template for the slot (ADR-022 Amendment 11). */
import { recordsApi } from "@/api/records";
import type { GuidelineRequirement } from "@/api/guidelines";
import { RequirementTemplate } from "@/features/guidelines/requirementGuide";
import { TemplateDownload } from "@/features/guidelines/TemplateDownload";
import type { DocumentRequestItem } from "@/types/records";

export function RequestedTemplate({ item, requirement, asker }: {
  item: Pick<DocumentRequestItem, "id" | "label" | "template_name"> | null;
  requirement: GuidelineRequirement | null;
  /** Who asked, as the server words it, e.g. "IERC". */
  asker: string | null;
}) {
  if (item?.template_name) {
    return (
      <TemplateDownload
        fileName={item.template_name}
        label={`Download ${asker ? `${asker}'s` : "the requester's"} ${item.label} Template, ${item.template_name}`}
        download={() => recordsApi.documentRequestTemplate(item.id)}
      />
    );
  }
  return <RequirementTemplate requirement={requirement} />;
}
