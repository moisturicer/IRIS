import { useCallback, useEffect, useRef, useState, type DependencyList } from "react";

import { isRequestTimeout } from "@/api/requestPolicy";

/**
 * - `loading`: a read is in flight.
 * - `ready`: `data` answers the current inputs.
 * - `interrupted`: no answer in time; offer `retry`, not a refusal (IR-914).
 * - `failed`: the server or network answered with an error.
 */
export type ApiReadStatus = "loading" | "ready" | "interrupted" | "failed";

export interface ApiRead<T> {
  status: ApiReadStatus;
  data: T | undefined;
  error: unknown;
  /** The only way a read is repeated (see `api/requestPolicy.ts`). */
  retry: () => void;
  /** For a live hint (ADR-073): what is shown stays until the new answer, and a failure leaves it. */
  refresh: () => void;
}

type Settled<T> = Omit<ApiRead<T>, "retry" | "refresh">;

const LOADING = { status: "loading", data: undefined, error: undefined } as const;

/**
 * A read tied to the life of a screen (IR-914, ADR-061). `read` gets an `AbortSignal`, aborted on unmount
 * and when `deps` change. A late answer is dropped even if the call ignores the signal, so **a stale
 * response never replaces a newer one**. `deps` are its inputs; `read` is not one. It never retries itself.
 */
export function useApiRead<T>(
  read: (signal: AbortSignal) => Promise<T>,
  deps: DependencyList,
): ApiRead<T> {
  const [state, setState] = useState<Settled<T>>(LOADING);
  const [attempt, setAttempt] = useState(0);
  const quiet = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    const isQuiet = quiet.current;
    quiet.current = false;
    if (!isQuiet) setState(LOADING);

    // So a synchronous throw fails like any other.
    new Promise<T>((resolve) => resolve(read(controller.signal))).then(
      (data) => {
        if (controller.signal.aborted) return;
        setState({ status: "ready", data, error: undefined });
      },
      (error: unknown) => {
        // A cancelled read is not a failure; a failed quiet refresh keeps what is shown.
        if (controller.signal.aborted || isQuiet) return;
        setState({
          status: isRequestTimeout(error) ? "interrupted" : "failed",
          data: undefined,
          error,
        });
      },
    );

    return () => controller.abort();
    // `read` is deliberately not a dependency; `deps` are its inputs.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, attempt]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  const refresh = useCallback(() => {
    quiet.current = true;
    setAttempt((n) => n + 1);
  }, []);

  return { ...state, retry, refresh };
}
