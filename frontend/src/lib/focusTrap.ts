/**
 * The keyboard half of a modal dialog (IR-158). `nextTrapFocus` never inspects its elements, so it is
 * testable without a DOM.
 */

/** Every element a user can Tab to; `tabindex="-1"` means focusable by script only. */
const TABBABLE = [
  "a[href]",
  "button:not([disabled])",
  "input:not([disabled])",
  "select:not([disabled])",
  "textarea:not([disabled])",
  "iframe",
  "summary",
  "audio[controls]",
  "video[controls]",
  "[contenteditable]:not([contenteditable=\"false\"])",
  "[tabindex]",
]
  // Every selector above still has to clear this: `tabindex="-1"` means
  // "focusable by script, not by Tab", and a `<button tabindex="-1">` matches
  // `button:not([disabled])` no matter what the last selector says.
  .map((sel) => `${sel}:not([tabindex="-1"])`)
  .join(",");

export function tabbableWithin(root: HTMLElement): HTMLElement[] {
  return oneStopPerRadioGroup(Array.from(root.querySelectorAll<HTMLElement>(TABBABLE)).filter((el) => {
    // `offsetParent` is null for `display: none`, and also for `position: fixed`, which the client rect lets
    // through.
    if (el.offsetParent === null && el.getClientRects().length === 0) return false;
    // `visibility: hidden` passes the check above, but browsers don't Tab to it.
    if (getComputedStyle(el).visibility === "hidden") return false;
    return !hiddenByClosedDetails(el);
  }));
}

/**
 * True when a closed `<details>` hides `el` (IR-516). Chrome hides its content without `display: none`, so
 * it passes the layout check, and focusing it silently fails after the trap has swallowed Tab. Only the
 * first `<summary>` child stays visible; every closed ancestor counts.
 */
function hiddenByClosedDetails(el: HTMLElement): boolean {
  for (let child: Element = el, parent = el.parentElement; parent; child = parent, parent = parent.parentElement) {
    if (!(parent instanceof HTMLDetailsElement) || parent.open) continue;
    if (child !== parent.querySelector(":scope > summary")) return true;
  }
  return false;
}

/**
 * A radio group is one Tab stop, as browsers make it (IR-408): the checked radio, or the first. The trap
 * handles Tab itself, so listing every radio would walk the group.
 */
export function oneStopPerRadioGroup(elements: HTMLElement[]): HTMLElement[] {
  const isRadio = (el: HTMLElement): el is HTMLInputElement =>
    el instanceof HTMLInputElement && el.type === "radio" && el.name !== "";
  return elements.filter((el) => {
    if (!isRadio(el)) return true;
    const group = elements.filter((other): other is HTMLInputElement =>
      isRadio(other) && other.name === el.name && other.form === el.form,
    );
    const checked = group.find((radio) => radio.checked);
    return el === (checked ?? group[0]);
  });
}

/**
 * Where Tab should land next, inside `focusables`. `null` when there is nothing to focus, so the keypress
 * goes through. If focus has escaped, pull it back to the near end.
 */
export function nextTrapFocus<T>(
  focusables: readonly T[],
  current: T | null,
  shiftKey: boolean,
): T | null {
  if (focusables.length === 0) return null;

  const index = current === null ? -1 : focusables.indexOf(current);

  if (index === -1) {
    return shiftKey ? focusables[focusables.length - 1] : focusables[0];
  }

  const delta = shiftKey ? -1 : 1;
  // `+ length` keeps the modulo positive when stepping backward off the front.
  const next = (index + delta + focusables.length) % focusables.length;
  return focusables[next];
}
