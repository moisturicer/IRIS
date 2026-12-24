import { CloseIcon } from "./CloseIcon";

interface DialogCloseXProps {
  readonly onClose: () => void;
}

/** The X that closes a centred dialog (IR-1327), 44px, named "Close". The panel must be `relative`. */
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
