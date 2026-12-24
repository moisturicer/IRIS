import type { ReactNode } from "react";

/** A wizard field's error (IR-360), with a glyph so it is not colour alone. */
export function FieldError({ id, children }: { id?: string; children: ReactNode }) {
  return (
    <p id={id} className="flex items-start gap-1.5 text-small text-attention mt-1">
      <i className="fas fa-circle-exclamation mt-0.5 shrink-0" aria-hidden />
      {children}
    </p>
  );
}
