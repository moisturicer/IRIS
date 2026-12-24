import { cn } from "@/lib/utils";

export const ASK_IRIS_NOTICE =
  "Ask IRIS can make mistakes. Check important details against the cited papers.";

export function AskIrisNotice({ className }: { className?: string }) {
  return <p className={cn("text-label leading-snug text-ink-quiet text-pretty break-words", className)}>{ASK_IRIS_NOTICE}</p>;
}
