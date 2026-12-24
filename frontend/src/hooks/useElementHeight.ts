import { useEffect, useState } from "react";

/**
 * Border-box height, padding included (IR-477). 0 until measured. A callback ref, so a remounted element is
 * observed afresh.
 */
export function useElementHeight<T extends HTMLElement>(): [(element: T | null) => void, number] {
  const [element, setElement] = useState<T | null>(null);
  const [height, setHeight] = useState(0);

  useEffect(() => {
    if (!element || typeof ResizeObserver === "undefined") {
      setHeight(0);
      return;
    }
    const observer = new ResizeObserver(([entry]) => {
      const box = entry.borderBoxSize?.[0];
      setHeight(Math.ceil(box ? box.blockSize : entry.target.getBoundingClientRect().height));
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, [element]);

  return [setElement, height];
}
