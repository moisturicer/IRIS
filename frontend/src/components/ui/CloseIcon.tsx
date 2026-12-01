/**
 * The X that closes a dialog, drawn inline (IR-1365). `Modal` and
 * `DialogCloseX` share it. Not Font Awesome's `fa-times`: that font comes from
 * a CDN, and if it fails to load the close control would be invisible.
 */
export function CloseIcon() {
  return (
    <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={3} strokeLinecap="round" aria-hidden focusable={false}>
      <path d="M6 6l12 12M18 6L6 18" />
    </svg>
  );
}
