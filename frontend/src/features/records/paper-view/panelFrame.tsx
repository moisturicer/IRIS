/** The side panel's frame: its sizes, places and edge. Ask IRIS, Notes and UniLink share it. */
import type { KeyboardEvent, PointerEvent } from "react";

/** A square icon control in the panel's header: quiet at rest, a grey wash on hover. */
export const ICON_BUTTON =
  "relative inline-flex size-9 shrink-0 items-center justify-center rounded-control text-ink-quiet transition-colors " +
  "hover:bg-selected hover:text-ink disabled:cursor-not-allowed disabled:text-ink-quiet disabled:hover:bg-transparent";

/** 360px, the first width, and a quarter more (IR-569). */
export const PANEL_WIDTH_DEFAULT = 450;
export const PANEL_WIDTH_MIN = 320;

/**
 * The reader's width, held to what the layout can spare: at most half the
 * workspace, and in the Paper workspace what leaves the paper 640px. Never
 * under the minimum.
 */
export function fitPanelWidth(preferred: number, room: number): number {
  return Math.round(Math.max(PANEL_WIDTH_MIN, Math.min(preferred, room)));
}

/**
 * The panel's left edge, which the reader drags (or arrows) to size it
 * (IR-569). The panel is anchored to the right, so its width is how far the
 * pointer is from the right edge.
 */
export function ResizeEdge({
  width,
  max,
  onChange,
  label = "Resize Ask IRIS",
}: {
  width: number;
  max: number;
  onChange: (width: number) => void;
  /** Names the panel being resized: Ask IRIS and Notes share this edge. */
  label?: string;
}) {
  const clampTo = (n: number) => Math.max(PANEL_WIDTH_MIN, Math.min(n, max));
  const drag = (e: PointerEvent<HTMLDivElement>) => {
    if (!e.currentTarget.hasPointerCapture?.(e.pointerId)) return;
    const right = e.currentTarget.parentElement?.getBoundingClientRect().right ?? 0;
    onChange(clampTo(right - e.clientX));
  };
  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    const step = e.shiftKey ? 80 : 24;
    if (e.key === "ArrowLeft") onChange(clampTo(width + step));
    else if (e.key === "ArrowRight") onChange(clampTo(width - step));
    else if (e.key === "Home") onChange(PANEL_WIDTH_MIN);
    else if (e.key === "End") onChange(max);
    else return;
    e.preventDefault();
  };
  return (
    <div
      role="separator"
      aria-orientation="vertical"
      aria-label={label}
      aria-valuemin={PANEL_WIDTH_MIN}
      aria-valuemax={max}
      aria-valuenow={width}
      tabIndex={0}
      onKeyDown={onKeyDown}
      onPointerDown={(e) => e.currentTarget.setPointerCapture?.(e.pointerId)}
      onPointerMove={drag}
      onDoubleClick={() => onChange(clampTo(PANEL_WIDTH_DEFAULT))}
      className="hidden reading-split:block absolute inset-y-0 left-0 z-10 w-1.5 cursor-col-resize touch-none transition-colors hover:bg-action/30 focus-visible:bg-action/40 focus:outline-none"
    />
  );
}

/**
 * Everywhere else on the record page: the same panel as a column the page
 * makes room for, so it never covers what it sits beside. Stuck below the
 * record bar and as tall as what is left of the window.
 */
export const DOCKED_PANEL_CLASS =
  "fixed inset-0 z-40 " +
  "reading-split:sticky reading-split:inset-auto reading-split:top-14 reading-split:z-20 reading-split:self-start " +
  "reading-split:h-[calc(100dvh-3.5rem)] reading-split:shrink-0 reading-split:border-l reading-split:border-field";

/**
 * A minimized panel (IR-354): a bar along the bottom of the screen, no taller
 * than it needs, so a followed citation's passage is not under it. Only where
 * the panel would cover the paper; a column beside it is never minimized.
 */
export const MINIMIZED_SHEET_CLASS =
  "fixed inset-x-0 bottom-0 z-40 rounded-t-dialog border border-divider/70 shadow-card-md";
