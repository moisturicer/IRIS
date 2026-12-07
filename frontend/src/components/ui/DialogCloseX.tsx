import { CloseIcon } from "./CloseIcon";

interface DialogCloseXProps {
  readonly onClose: () => void;
}

/**
 * The X in a centred dialog's top-right corner, which closes it (IR-1327).
 * It shares `Modal`'s X and has the same 44px target. Its accessible name is
 * "Close", so a screen reader still says what it does. The dialog's panel must
 * be `relative`, as every dialog panel here already is.
 */
export function DialogCloseX({ onClose }: DialogCloseXProps) {
  return (
    <button
      type="button"
      onClick={onClose}
      className="absolute right-2 top-2 inline-flex min-h-11 min-w-11 items-center justify-center rounded-control p-1 text-ink-quiet hover:bg-disabled-surface hover:text-ink"
      aria-label="Close"
    >
      <CloseIcon />
    </button>
  );
}
