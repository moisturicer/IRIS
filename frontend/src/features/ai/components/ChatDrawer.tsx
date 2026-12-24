import { useId, useRef, type ReactNode } from "react";
import { useDialogFocus } from "@/hooks/useDialogFocus";
import { cn } from "@/lib/utils";

interface ChatDrawerProps {
  /** The drawer's name, its heading and its accessible name. */
  title:       string;
  description?: string;
  /** Which edge it comes from: history on the start side, sources on the end. */
  side:        "start" | "end";
  closeLabel:  string;
  onClose:     () => void;
  /** The control that opened it, recorded on activation: focus goes back there. */
  returnTo:    HTMLElement | null;
  children:    ReactNode;
}

/**
 * History or sources as a dialog over the answer on a narrow page (IR-570): the rest is inert, focus is trapped,
 * Escape or the scrim closes it, and focus returns to its button. Mounted only while open.
 */
export function ChatDrawer({ title, description, side, closeLabel, onClose, returnTo, children }: ChatDrawerProps) {
  const panelRef = useRef<HTMLDivElement>(null);
  const headingId = useId();
  useDialogFocus(true, panelRef, onClose, returnTo);

  return (
    <div className="absolute inset-0 z-40 flex">
      <div aria-hidden onClick={onClose} className="absolute inset-0 bg-ink/25" />
      <div
        ref={panelRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby={headingId}
        className={cn(
          "relative flex flex-col h-full w-[min(88%,320px)] bg-overlay focus:outline-none",
          side === "start"
            ? "mr-auto motion-safe:animate-panel-in-start shadow-card-md"
            : "ml-auto motion-safe:animate-panel-in shadow-card-md",
        )}
      >
        <div className="shrink-0 flex items-start gap-2 pl-4 pr-1.5 py-1.5 min-h-[56px] border-b border-divider">
          <div className="min-w-0 flex-1 py-2">
            <h2 id={headingId} className="text-heading font-semibold text-ink">{title}</h2>
            {description && <p className="text-2xs text-ink-quiet mt-0.5">{description}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={closeLabel}
            className="shrink-0 w-11 h-11 rounded-control flex items-center justify-center text-ink-quiet
              hover:bg-selected/60 hover:text-ink transition-colors"
          >
            <i className="fas fa-xmark text-base" aria-hidden />
          </button>
        </div>
        <div className="flex-1 min-h-0 flex flex-col">{children}</div>
      </div>
    </div>
  );
}
