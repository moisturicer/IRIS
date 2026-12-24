/**
 * Drawn inline, not Font Awesome: that font comes from a CDN, and a failed load would hide the close
 * control (IR-1365).
 */
export function CloseIcon() {
  return (
    <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={3} strokeLinecap="round" aria-hidden focusable={false}>
      <path d="M6 6l12 12M18 6L6 18" />
    </svg>
  );
}
