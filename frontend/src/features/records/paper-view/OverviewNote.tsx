import type { ReactNode } from "react";

/**
 * A single-line note for an AI Overview that has nothing to show (IR-526), with no card: the reader cannot act
 * on it. Meant for other unavailable reasons too (IR-564).
 */
export function OverviewNote({ children }: { children: ReactNode }) {
  return <p className="break-words text-xs text-ink-quiet">{children}</p>;
}
