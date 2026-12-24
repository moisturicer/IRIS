import { useEffect, useRef, useState } from "react";

/**
 * For when the control that opened a dialog is about to leave the page (IR-1028): attach `ref` to one that
 * survives (and isn't disabled during reload) and call `focusNext()` with the updates that remove the row.
 */
export function useFocusAfterCommit<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    if (!pending) return;
    ref.current?.focus();
    setPending(false);
  }, [pending]);

  return { ref, focusNext: () => setPending(true) };
}
