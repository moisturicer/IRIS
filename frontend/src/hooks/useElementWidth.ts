import { useEffect, useState } from "react";

/**
 * Content-box width via `ResizeObserver` (IR-352); 0 until measured. A callback ref, so a remounted element
 * is observed afresh. After the first, measurements wait `settleMs`, since a drag reports every frame.
 */
export function useElementWidth<T extends HTMLElement>(
  settleMs = 0,
): [(element: T | null) => void, number] {
  const [element, setElement] = useState<T | null>(null);
  const [width, setWidth] = useState(0);

  useEffect(() => {
    if (!element || typeof ResizeObserver === "undefined") return;
    let timer: number | undefined;
    let measured = false;

    const observer = new ResizeObserver(([entry]) => {
      const next = Math.round(entry.contentRect.width);
      window.clearTimeout(timer);
      if (!measured || settleMs <= 0) {
        measured = true;
        setWidth(next);
        return;
      }
      timer = window.setTimeout(() => setWidth(next), settleMs);
    });
    observer.observe(element);

    return () => {
      observer.disconnect();
      window.clearTimeout(timer);
    };
  }, [element, settleMs]);

  return [setElement, width];
}
