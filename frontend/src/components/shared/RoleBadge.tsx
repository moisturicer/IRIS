import { Badge } from "@/components/ui/Badge";

interface RoleBadgeProps {
  role: string;
}

// A role is not a state, so it takes no status tone (IR-359).
export function RoleBadge({ role }: RoleBadgeProps) {
  return <Badge>{role}</Badge>;
}
