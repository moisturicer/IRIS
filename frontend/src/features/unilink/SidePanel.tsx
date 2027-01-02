import { useId, useRef, useState, type ReactNode } from "react";

import { FOCUS_RING } from "@/components/ui/interaction";
import { fitPanelWidth, ICON_BUTTON, MINIMIZED_SHEET_CLASS, PANEL_WIDTH_MIN, ResizeEdge } from "@/features/records/paper-view/panelFrame";
import { useDialogFocus } from "@/hooks/useDialogFocus";
import { cn } from "@/lib/utils";

const WIDTH_KEY = "iris-unilink-panel-width";
const WIDTH_DEFAULT = 380;
/** What the proposal beside it keeps. */
const TEXT_MIN = 440;

function readWidth(): number {
  try {
    const saved = Number(window.localStorage.getItem(WIDTH_KEY));
    return saved >= PANEL_WIDTH_MIN ? saved : WIDTH_DEFAULT;
  } catch {
    return WIDTH_DEFAULT;
  }
}

interface SidePanelProps {
  title: string;
  /** Whose summary it is, when it isn't your own. */
  about?: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  /** Over the page, where there is no room beside it. */
  covering: boolean;
  /** Tucked into a bar while a cited sentence is read under it. */
  tucked: boolean;
  onRestore: () => void;
  workspaceWidth: number;
  action?: ReactNode;
  children: ReactNode;
}

/** UniLink's sidebar, in the frame Ask IRIS has beside a paper. */
export function SidePanel({ title, about, open, onOpenChange, covering, tucked, onRestore, workspaceWidth, action, children }: SidePanelProps) {
  const [width, setWidth] = useState(readWidth);
  const [opener, setOpener] = useState<HTMLButtonElement | null>(null);
  const panel = useRef<HTMLElement>(null);
  const headingId = useId();
  const modal = open && covering && !tucked;
  useDialogFocus(modal, panel, () => onOpenChange(false), opener);

  const max = workspaceWidth > 0 ? Math.max(PANEL_WIDTH_MIN, Math.min(Math.floor(workspaceWidth / 2), workspaceWidth - TEXT_MIN)) : 640;
  const resize = (next: number) => {
    setWidth(next);
    try { window.localStorage.setItem(WIDTH_KEY, String(next)); } catch { /* It just isn't remembered. */ }
  };
  const close = () => {
    onOpenChange(false);
    window.setTimeout(() => opener?.focus());
  };

  return (
    <>
      <button ref={setOpener} type="button" hidden={open} onClick={() => { onOpenChange(true); if (!covering) window.setTimeout(() => panel.current?.focus()); }}
        className={cn("fixed bottom-5 right-5 z-30 min-h-14 items-center gap-2.5 rounded-full border border-field bg-surface px-5 text-control font-semibold text-ink shadow-card-md",
          "transition-colors duration-200 hover:bg-disabled-surface reading-split:right-8", open ? "hidden" : "inline-flex", FOCUS_RING)}>
        <i className="fas fa-link text-accent" aria-hidden />{title}
      </button>
      {open && (
        <aside ref={panel} tabIndex={-1} aria-labelledby={headingId} role={modal ? "dialog" : undefined} aria-modal={modal || undefined}
          style={covering ? undefined : { width: fitPanelWidth(width, max) }}
          className={cn("flex flex-col overflow-hidden bg-canvas focus:outline-none motion-safe:animate-panel-in",
            !covering ? "sticky top-14 z-20 h-[calc(100dvh-3.5rem)] shrink-0 self-start border-l border-field"
              : tucked ? MINIMIZED_SHEET_CLASS : "fixed inset-0 z-40")}>
          {!covering && <ResizeEdge width={fitPanelWidth(width, max)} max={max} onChange={resize} label="Resize the sidebar" />}
          {tucked && (
            <button type="button" onClick={onRestore} aria-label={`${title}: back to the summary`}
              className="flex min-h-14 w-full items-center gap-3 px-4 py-2 text-left transition-colors duration-200 hover:bg-selected/60">
              <i className="fas fa-link shrink-0 text-accent" aria-hidden />
              <span className="min-w-0 flex-1">
                <span className="block font-display text-lg font-semibold leading-tight text-ink">{title}</span>
                <span className="block text-2xs text-ink-quiet">Back to the summary</span>
              </span>
              <i className="fas fa-chevron-up text-xs text-ink-quiet" aria-hidden />
            </button>
          )}
          <div hidden={tucked} className="shrink-0 border-b border-divider/70 bg-disabled-surface px-4 pb-3 pt-3">
            <div className="flex items-center gap-2">
              <PanelTitle id={headingId}>{title}</PanelTitle>
              <span className="flex-1" />
              <button type="button" onClick={close} aria-label="Close the sidebar" title="Close" className={cn(ICON_BUTTON, covering && "size-11", FOCUS_RING)}>
                <i className="fas fa-xmark" aria-hidden />
              </button>
            </div>
            {/* Beside the page, its heading already says this. */}
            {about && covering && <p className="mt-2 break-words text-2xs text-ink-quiet">{about}</p>}
          </div>
          <div hidden={tucked} className="scrollbar-thin min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 py-4">{children}</div>
          <div hidden={tucked} className="shrink-0 border-t border-divider/70 px-4 py-3 text-center">
            {action}
            <p className="text-2xs text-ink-quiet">AI can be wrong. Check the sources.</p>
          </div>
        </aside>
      )}
    </>
  );
}

/** The same summary in the page itself, where there is no room beside it. */
export function InlinePanel({ title, action, children }: Pick<SidePanelProps, "title" | "action" | "children">) {
  const id = useId();
  return (
    <section aria-labelledby={id} className="mt-6 overflow-hidden rounded-card border border-field bg-canvas">
      <div className="flex items-center gap-2 border-b border-divider/70 bg-disabled-surface px-4 py-3"><PanelTitle id={id}>{title}</PanelTitle></div>
      <div className="px-4 py-4">{children}</div>
      <div className="border-t border-divider/70 px-4 py-3 text-center">
        {action}
        <p className="text-2xs text-ink-quiet">AI can be wrong. Check the sources.</p>
      </div>
    </section>
  );
}

function PanelTitle({ id, children }: { id: string; children: ReactNode }) {
  return (
    <>
      <i className="fas fa-link shrink-0 text-accent" aria-hidden />
      <h2 id={id} className="font-display text-xl font-semibold leading-none text-ink">{children}</h2>
      <span className="rounded-control border border-field px-1 text-3xs font-semibold text-ink-quiet">AI</span>
    </>
  );
}
