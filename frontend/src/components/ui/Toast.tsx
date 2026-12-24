import { TONES } from "@/components/ui/statusTones";
import { useUIStore, type Toast } from "@/store/ui.store";

type Kind = Toast["type"];

// A kind is carried three ways (IR-359): tone, glyph and a word a screen reader hears. The tone must be
// opaque (IR-558), or page text shows through a floating toast.
const INFO_TONE = "bg-overlay text-ink ring-1 ring-divider";
const KIND: Record<Kind, { tone: string; icon: string; word: string; dismiss: string }> = {
  success: {
    tone: TONES.settled, icon: "fa-circle-check", word: "Success:",
    dismiss: "text-ink-quiet hover:text-ink",
  },
  error: {
    tone: TONES.attention, icon: "fa-circle-xmark", word: "Error:",
    dismiss: "text-ink-quiet hover:text-ink",
  },
  info: {
    tone: INFO_TONE, icon: "fa-circle-info", word: "Notice:",
    dismiss: "text-ink-quiet hover:text-ink",
  },
};

export function ToastContainer() {
  const { toasts, removeToast } = useUIStore();

  return (
    <div className="fixed bottom-5 right-5 z-[100] flex flex-col gap-2 pointer-events-none">
      {toasts.map((t) => {
        const kind = KIND[t.type];
        const action = t.action;
        return (
          <div
            key={t.id}
            role={t.type === "error" ? "alert" : undefined}
            className={`pointer-events-auto flex items-start gap-3 w-80 rounded-card px-4 py-3 shadow-lg
              text-body ${kind.tone}`}
          >
            <i className={`fa ${kind.icon} mt-0.5 shrink-0`} aria-hidden />
            <span className="sr-only">{kind.word}</span>
            <p className="flex-1">{t.message}</p>
            {action && (
              <button
                type="button"
                onClick={() => { removeToast(t.id); action.onClick(); }}
                className={`shrink-0 font-semibold underline underline-offset-2 ${kind.dismiss}`}
              >
                {action.label}
              </button>
            )}
            <button
              onClick={() => removeToast(t.id)}
              className={`shrink-0 ${kind.dismiss}`}
              aria-label="Dismiss"
            >
              <i className="fa fa-times text-small" aria-hidden />
            </button>
          </div>
        );
      })}
    </div>
  );
}
