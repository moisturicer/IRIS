import { useState } from "react";
import { cn } from "@/lib/utils";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import type { ConversationFile } from "@/api/runtimeReader";

/**
 * Saves a Conversation as Markdown (IR-1167). The file comes from the runtime
 * under the reader's grant: exactly what reopening the Conversation shows.
 */
export function DownloadConversation({ download, className }: {
  download: () => Promise<ConversationFile>;
  className?: string;
}) {
  const [state, setState] = useState<"idle" | "busy" | "failed">("idle");
  const save = async () => {
    setState("busy");
    try {
      const { blob, filename } = await download();
      const url = URL.createObjectURL(blob);
      const link = Object.assign(document.createElement("a"), { href: url, download: filename });
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      setState("idle");
    } catch {
      setState("failed");
    }
  };
  return <>
    <button type="button" onClick={() => void save()} disabled={state === "busy"}
      aria-label="Download conversation as Markdown" title="Download as Markdown"
      className={cn("relative inline-flex size-9 shrink-0 items-center justify-center rounded-control text-ink-quiet",
        "hover:bg-selected/60 hover:text-ink disabled:cursor-wait", COLOUR_TRANSITION, FOCUS_RING, className)}>
      <i className={cn("fas text-small", state === "busy" ? "fa-spinner fa-spin" : "fa-download")} aria-hidden />
    </button>
    {state === "failed" && <span role="alert" className="text-label text-accent">Download failed. Try again.</span>}
  </>;
}
