import { useEffect, useId, useRef, useState } from "react";
import { DialogCloseX } from "@/components/ui/DialogCloseX";
import { useDialogFocus } from "@/hooks/useDialogFocus";
import type { AccountLock } from "@/features/auth/loginFailure";

function formatCountdown(totalSeconds: number): string {
  const m = Math.floor(totalSeconds / 60);
  const s = totalSeconds % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

function secondsUntil(endAt: number): number {
  return Math.max(0, Math.ceil((endAt - Date.now()) / 1000));
}

interface AccountLockedModalProps {
  open: boolean;
  onClose: () => void;
  /** Which lock it is. It holds no duration of its own (IR-555). */
  lock: AccountLock | null;
  /** The sign-in control is disabled while this opens; preserve its identity. */
  returnTo?: HTMLElement | null;
}

/**
 * Says which lock refused the sign-in, and when it lifts only when someone
 * actually knows (IR-555): a countdown to the server's `unlock_at`, or the
 * browser's own lock's time, and no time at all for RDCO's lock, which lifts
 * only when RDCO unlocks it.
 */
export function AccountLockedModal({ open, onClose, lock, returnTo }: AccountLockedModalProps) {
  const panelRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  const descriptionId = useId();
  // The panel takes focus, so the X opens without an outline (IR-1364).
  useDialogFocus(open && lock !== null, panelRef, onClose, returnTo, panelRef);
  const endAt = lock?.by === "attempts" ? lock.unlockAt : null;
  const [remaining, setRemaining] = useState(() => (endAt === null ? 0 : secondsUntil(endAt)));

  useEffect(() => {
    if (!open || endAt === null) return;
    const tick = () => {
      const secs = secondsUntil(endAt);
      setRemaining(secs);
      if (secs <= 0) onClose();
    };
    tick();
    const id = globalThis.setInterval(tick, 1000);
    return () => globalThis.clearInterval(id);
  }, [open, endAt, onClose]);

  if (!open || !lock) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/40" aria-hidden onClick={onClose} />
      <div
        ref={panelRef}
        tabIndex={-1}
        className="relative max-h-screen overflow-y-auto bg-white rounded-dialog shadow-xl w-full max-w-sm px-8 py-8 text-center outline-none"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={descriptionId}
      >
        {/* Closed by the X, Escape or a click outside (IR-1327). */}
        <DialogCloseX onClose={onClose} />

        <div className="mx-auto w-14 h-14 rounded-full bg-stone-100 flex items-center justify-center mb-5">
          <svg className="w-7 h-7 text-brand" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden>
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
            />
          </svg>
        </div>

        <h2 id={titleId} className="text-title font-bold text-stone-900">
          Account Locked
        </h2>
        <p id={descriptionId} className="mt-3 text-body text-stone-600 leading-relaxed text-justified">
          {lock.by === "admin" ? (
            <>
              An administrator has locked this account, and it stays locked until they unlock it, so
              trying again won&apos;t help. Contact an administrator to have it unlocked.
            </>
          ) : endAt === null ? (
            <>
              Too many failed sign-in attempts, so sign-in is paused for this account. Try again
              later, or contact an administrator if it stays locked.
            </>
          ) : (
            <>
              Too many failed sign-in attempts. Please try again in{" "}
              <span className="font-bold text-brand tabular-nums">{formatCountdown(remaining)}</span>
            </>
          )}
        </p>
      </div>
    </div>
  );
}
