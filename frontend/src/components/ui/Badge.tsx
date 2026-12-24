import { TONES } from "@/components/ui/statusTones";

type BadgeVariant = "default" | "success" | "warning" | "danger" | "info" | "neutral";

interface BadgeProps {
  variant?: BadgeVariant;
  children: React.ReactNode;
  className?: string;
}

// The palette has one grey, so several variants read as quiet; the label tells them apart (IR-359).
const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  default: TONES.quiet,
  success: TONES.settled,
  warning: TONES.active,
  danger:  TONES.attention,
  info:    TONES.quiet,
  neutral: TONES.quiet,
};

export function Badge({ variant = "default", children, className = "" }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-label font-medium
        ${VARIANT_CLASSES[variant]} ${className}`}
    >
      {children}
    </span>
  );
}
