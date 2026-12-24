import type { ReactNode, Ref } from "react";

export type AuthAlertVariant = "error" | "warning";

interface AuthAlertProps {
  readonly variant: AuthAlertVariant;
  readonly title: string;
  readonly children: ReactNode;
  /** When given, the alert can take focus, so a screen can move focus to it as an error summary (ADR-045 §7). */
  readonly focusRef?: Ref<HTMLDivElement>;
}

// Errors take solid maroon, a warning soft maroon (IR-359). The glyph and title carry the meaning.
function AlertIcon({ variant }: { variant: AuthAlertVariant }) {
  const bg =
    variant === "warning" ? "bg-selected text-accent" : "bg-action text-action-ink";

  return (
    <span
      className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-heading font-bold ${bg}`}
      aria-hidden
    >
      !
    </span>
  );
}

export function AuthAlert({ variant, title, children, focusRef }: AuthAlertProps) {
  return (
    <div
      ref={focusRef}
      tabIndex={focusRef ? -1 : undefined}
      className="relative mb-6 rounded-control border border-field bg-surface px-4 py-3 text-accent"
      role="alert"
    >
      <div className="flex gap-3">
        <AlertIcon variant={variant} />
        <div className="min-w-0 flex-1">
          <p className="text-body font-bold">{title}</p>
          <div className="mt-1 text-body leading-relaxed">{children}</div>
        </div>
      </div>
    </div>
  );
}
