import { cn } from "@/lib/utils";

export type Kind = "need" | "offer";
/** How a team meets that side of your proposal. Never what they lack (ADR-082 §8). */
export type Fit = "full" | "partial";

const fits = (kind: Kind, fit: Fit) => (kind === "offer" ? "Wants your offer" : fit === "partial" ? "Partly fits your need" : "Fits your need");

/** Which side of your proposal a line is about. With `fit`, which way it goes between you and a team. */
export function KindTag({ kind, id, fit }: { kind: Kind; id?: string; fit?: Fit }) {
  return (
    <span id={id} className={cn("inline-block shrink-0 rounded-control px-1.5 py-px text-2xs font-semibold",
      kind === "offer" ? "bg-disabled-surface text-ink-quiet" : fit === "partial" ? "text-accent ring-1 ring-inset ring-accent/40" : "bg-accent/10 text-accent")}>
      {fit ? fits(kind, fit) : kind === "need" ? "Need" : "Offer"}
    </span>
  );
}
