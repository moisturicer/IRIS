/**
 * A tour target counts only while someone could see it: in the page and not under an inert or hidden
 * ancestor. Layout is not consulted, so the rule is the same with or without it.
 */
export function reachable(id: string): HTMLElement | null {
  const el = document.getElementById(id);
  return el && !el.closest('[inert],[aria-hidden="true"]') ? el : null;
}
