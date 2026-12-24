import { Suspense, type ReactNode } from "react";

import { Spinner } from "@/components/ui/Spinner";
import { reloadPage } from "@/lib/readFailure";

interface DeferredPageProps {
  /** What is loading, in the reader's words, without the ellipsis (IR-1098). */
  message: string;
  children: ReactNode;
}

/**
 * Keeps the app shell visible while a route bundle loads. The spinner announces; the visible copy is
 * decorative, so it is heard once.
 */
export function DeferredPage({ message, children }: DeferredPageProps) {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-52 flex-col items-center justify-center gap-3 text-ink-quiet">
          <Spinner size="lg" label={message} onRetry={reloadPage} />
          <p aria-hidden="true" className="text-sm">{message}…</p>
        </div>
      }
    >
      {children}
    </Suspense>
  );
}
