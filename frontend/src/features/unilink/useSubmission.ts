import { useEffect, useState } from "react";

import { unilinkApi } from "@/api/unilink";
import { useApiRead } from "@/hooks/useApiRead";
import { readFailureKind } from "@/lib/readFailure";
import type { Submission } from "@/types/unilink";

import { isFinished } from "./words";

export const POLL_MS = 4_000;
/** A search can wait behind others for hours, so an old one is asked about less often. */
export const SLOW_POLL_MS = 15_000;
const SLOW_AFTER_MS = 120_000;

/** Not a submission is a failed read; a list of the wrong shape is one that isn't ready (CODING_STANDARDS F1). */
function asSubmission(data: Submission): Submission {
  if (!data || typeof data.id !== "string" || typeof data.state !== "string") throw new Error("Not a submission");
  const list = <T,>(value: T[] | null): T[] | null => (Array.isArray(value) ? value : null);
  return {
    ...data, gaps: list(data.gaps), offers: list(data.offers), more: list(data.more),
    matches: list(data.matches), papers: list(data.papers),
  };
}

/** One of your submissions, asked for again while its search is running and the tab is in view. */
export function useSubmission(id: string) {
  const read = useApiRead((signal) => unilinkApi.get(id, { signal }).then(({ data }) => asSubmission(data)), [id]);
  const [newer, setNewer] = useState<{ after: Submission; submission: Submission } | null>(null);
  const [gone, setGone] = useState(false);

  // A fresh first read replaces whatever was polled after the last one.
  const submission = newer && newer.after === read.data ? newer.submission : read.data;
  const first = read.data;
  const running = submission !== undefined && !isFinished(submission.state);

  useEffect(() => {
    if (!running || !first || gone) return;
    const controller = new AbortController();
    const since = Date.now();
    let timer: number;
    const wait = () => {
      timer = window.setTimeout(async () => {
        if (document.visibilityState === "visible") {
          try {
            const { data } = await unilinkApi.get(id, { signal: controller.signal });
            if (!controller.signal.aborted) setNewer({ after: first, submission: asSubmission(data) });
          } catch (err) {
            // One missed answer changes nothing on screen; the next one is asked for as usual.
            if (!controller.signal.aborted && readFailureKind(err) === "unavailable") setGone(true);
          }
        }
        if (!controller.signal.aborted) wait();
      }, Date.now() - since < SLOW_AFTER_MS ? POLL_MS : SLOW_POLL_MS);
    };
    wait();
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [id, first, running, gone]);

  return { ...read, submission, unavailable: gone || (read.status === "failed" && readFailureKind(read.error) === "unavailable") };
}
