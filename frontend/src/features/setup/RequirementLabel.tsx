import { Badge } from "@/components/ui/Badge";

/** Required or Optional (ADR-063 decision 3); never blocks submitting. Shared with Guidelines. */
export function RequirementLabel({ required, label }: { required: boolean; label?: string }) {
  return <Badge variant={required ? "warning" : "neutral"}>{label ?? (required ? "Required" : "Optional")}</Badge>;
}
