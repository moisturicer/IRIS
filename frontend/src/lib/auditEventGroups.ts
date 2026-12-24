import { AUDIT_EVENT_GROUPS } from "@/types/audit";

/**
 * The server owns which event types exist and their labels; the frontend only groups them (IR-913). An
 * ungrouped type appears under "Other"; a grouped key the server dropped is not listed.
 */

export interface AuditEventTypeOption {
  type: string;
  label: string;
}

export interface AuditEventTypeGroup {
  group: string;
  types: AuditEventTypeOption[];
}

export const OTHER_GROUP = "Other";

export function groupAuditEventTypes(options: AuditEventTypeOption[]): AuditEventTypeGroup[] {
  const byType = new Map(options.map((option) => [option.type, option]));
  const grouped = new Set<string>();

  const groups: AuditEventTypeGroup[] = [];
  for (const [group, members] of Object.entries(AUDIT_EVENT_GROUPS)) {
    const types: AuditEventTypeOption[] = [];
    for (const type of Object.keys(members)) {
      const option = byType.get(type);
      if (!option) continue;
      types.push(option);
      grouped.add(type);
    }
    if (types.length > 0) groups.push({ group, types });
  }

  const ungrouped = options.filter((option) => !grouped.has(option.type));
  if (ungrouped.length > 0) groups.push({ group: OTHER_GROUP, types: ungrouped });

  return groups;
}
