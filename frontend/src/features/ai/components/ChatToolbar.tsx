import { NotificationBell } from "@/components/layout/NotificationBell";
import { DownloadConversation } from "./DownloadConversation";
import type { ConversationFile } from "@/api/runtimeReader";
import { PANE_TITLE } from "@/components/layout/paneTitle";
import { cn } from "@/lib/utils";
import { ConversationsToggle } from "./ConversationSidebar";

interface ChatToolbarProps {
  sessionTitle:     string;
  /** Phones only (IR-1233): opens the conversations pane as a dialog. */
  phoneHistory?:    { open: boolean; onOpen: () => void; id?: string };
  /** Phones with a conversation open (IR-1234), so a screen never shows two New conversation icons. */
  onNewConversation?: () => void;
  /** Shown above the title once there is a conversation to name; an empty page's title is "Ask IRIS" itself. */
  eyebrow?:         boolean;
  /** The open Conversation as Markdown (IR-1167); absent for a new conversation. */
  onDownload?:      () => Promise<ConversationFile>;
}

export function ChatToolbar({
  sessionTitle,
  phoneHistory,
  onNewConversation,
  eyebrow = true,
  onDownload,
}: ChatToolbarProps) {
  // min-h-[56px] matches ConversationSidebar's header so both border-b rules line up.
  return (
    <header className="shrink-0 flex items-center gap-2 px-3 py-2.5 min-h-[56px] border-b border-divider/80">
      {phoneHistory && <ConversationsToggle id={phoneHistory.id} open={phoneHistory.open} onClick={phoneHistory.onOpen} asDialog />}

      <div className="flex min-w-0 flex-1 flex-wrap items-baseline gap-x-3 px-1">
        {eyebrow && <p className={cn("shrink-0", PANE_TITLE)}>Ask IRIS</p>}
        <h1 className={cn("min-w-0 break-words", eyebrow ? "text-body font-medium text-ink-quiet" : PANE_TITLE)}>{sessionTitle}</h1>
      </div>

      {onNewConversation && <button type="button" onClick={onNewConversation} aria-label="New conversation"
        className="inline-flex size-11 shrink-0 items-center justify-center rounded-control text-ink-quiet hover:bg-selected/60 hover:text-ink focus-visible:outline-accent">
        <i className="fas fa-plus text-label" aria-hidden />
      </button>}
      {onDownload && <DownloadConversation download={onDownload} />}


      {/* Phones only: AppShell draws no phone bar here, so the bell goes in this header. */}
      <div className="md:hidden">
        <NotificationBell />
      </div>
    </header>
  );
}
