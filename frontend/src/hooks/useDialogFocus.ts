import { useEffect, useRef, type RefObject } from "react";
import { nextTrapFocus, tabbableWithin } from "@/lib/focusTrap";

/** Oldest first. Only the newest hears Escape and Tab, so a question over a form closes alone (IR-1256). */
const openSurfaces: object[] = [];

function isTop(surface: object): boolean {
  return openSurfaces[openSurfaces.length - 1] === surface;
}

/**
 * The keyboard half of a modal surface (IR-158): Escape closes, focus moves in, Tab stays inside, focus
 * returns to the opener. Shared by `Modal` and Ask IRIS's phone drawers. Only the top surface acts.
 *
 * `panelRef` should carry `tabIndex={-1}`. `returnTo`: where focus returns when the opener can't be read
 * at open, because the page went inert in that render (IR-570). `initialFocus`: what takes focus instead
 * of the first control, so a popup after typing shows no outline (IR-1364).
 */
export function useDialogFocus(
  open: boolean,
  panelRef: RefObject<HTMLElement>,
  onClose: () => void,
  returnTo?: HTMLElement | null,
  initialFocus?: RefObject<HTMLElement>,
) {
  // Without it, closing drops focus to <body>.
  const triggerRef = useRef<HTMLElement | null>(null);
  const surfaceRef = useRef<object>({});

  useEffect(() => {
    if (!open) return;
    const surface = surfaceRef.current;
    openSurfaces.push(surface);
    return () => {
      const at = openSurfaces.lastIndexOf(surface);
      if (at >= 0) openSurfaces.splice(at, 1);
    };
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isTop(surfaceRef.current)) onClose();
    };
    document.addEventListener("keydown", handler);
    return () => document.removeEventListener("keydown", handler);
  }, [open, onClose]);

  useEffect(() => {
    if (!open) return;

    const active = document.activeElement;
    // Opened programmatically, <body> is the active element; recording it
    // would make the restore a silent no-op that looks like it worked.
    triggerRef.current =
      returnTo ?? (active instanceof HTMLElement && active !== document.body ? active : null);

    const panel = panelRef.current;
    if (panel) {
      const target = initialFocus?.current ?? tabbableWithin(panel)[0] ?? panel;
      target.focus();
    }

    return () => {
      // A trigger the dialog unmounted cannot take focus back; focusing a
      // detached node sends it to <body>, the bug this restore exists to stop.
      const trigger = triggerRef.current;
      if (trigger && trigger.isConnected) trigger.focus();
      triggerRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, panelRef]);

  useEffect(() => {
    if (!open) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key !== "Tab" || !isTop(surfaceRef.current)) return;
      const panel = panelRef.current;
      if (!panel) return;

      const focusables = tabbableWithin(panel);
      const current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
      const next = nextTrapFocus(focusables, current, e.shiftKey);
      // Nothing to trap onto: let Tab through rather than strand the user.
      if (!next) return;

      e.preventDefault();
      next.focus();
    };
    document.addEventListener("keydown", handler);
    return () => document.removeEventListener("keydown", handler);
  }, [open, panelRef]);
}
