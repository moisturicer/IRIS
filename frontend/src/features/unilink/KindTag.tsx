import { cn } from "@/lib/utils";

export type Kind = "need" | "offer";
const LABEL = { need: "Need", offer: "Offer" } as const;
const YOURS = { need: "Your need", offer: "Your offer" } as const;

/** Which side of your proposal a line is about. The same mark on a card and in the sidebar. */
export function KindTag({ kind, id, yours = false }: { kind: Kind; id?: string; /** Says whose, where another team is on the page. */ yours?: boolean }) {
  return (
    <span id={id} className={cn("inline-block shrink-0 rounded-control px-1.5 py-px text-2xs font-semibold",
      kind === "need" ? "bg-accent/10 text-accent" : "bg-disabled-surface text-ink-quiet")}>{yours ? YOURS[kind] : LABEL[kind]}</span>
  );
}
