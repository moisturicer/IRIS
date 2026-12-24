import { useCallback, useEffect, useState } from "react";

import { Button } from "./Button";

export const SLOW_AFTER_MS = 2_000;
export const STUCK_AFTER_MS = 10_000;
/** Placeholder shapes wait this long (IR-1314), so a fast or empty answer never flashes rows it won't have. */
export const SHOW_PLACEHOLDER_AFTER_MS = 400;

export type LoadStage = "loading" | "slow" | "stuck";

/** Counts from mount, which is when a screen starts waiting; `restart` begins again on a retry. */
export function useLoadStage(): { stage: LoadStage; restart: () => void } {
  const [stage, setStage] = useState<LoadStage>("loading");
  const [run, setRun] = useState(0);

  useEffect(() => {
    setStage("loading");
    const slow = setTimeout(() => setStage("slow"), SLOW_AFTER_MS);
    const stuck = setTimeout(() => setStage("stuck"), STUCK_AFTER_MS);
    return () => {
      clearTimeout(slow);
      clearTimeout(stuck);
    };
  }, [run]);

  const restart = useCallback(() => setRun((n) => n + 1), []);
  return { stage, restart };
}

/** False until `SHOW_PLACEHOLDER_AFTER_MS`, then true for good, so a retry doesn't blank the shapes. */
export function usePlaceholderDelay(): boolean {
  const [show, setShow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setShow(true), SHOW_PLACEHOLDER_AFTER_MS);
    return () => clearTimeout(timer);
  }, []);
  return show;
}

interface SlowLoadNoticeProps {
  stage: LoadStage;
  onRetry?: () => void;
  onRestart: () => void;
  className?: string;
}

/** No live region of its own: every caller already puts it inside one. */
export function SlowLoadNotice({ stage, onRetry, onRestart, className = "" }: SlowLoadNoticeProps) {
  if (stage === "loading") return null;
  return (
    <div className={`flex flex-col items-center gap-2 text-center text-small text-ink ${className}`}>
      <p>{stage === "slow" ? "Still working…" : "This is taking too long."}</p>
      {stage === "stuck" && onRetry && (
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => {
            onRestart();
            onRetry();
          }}
        >
          Try again
        </Button>
      )}
    </div>
  );
}
