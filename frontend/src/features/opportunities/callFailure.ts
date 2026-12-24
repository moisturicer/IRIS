import { errorDetail } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";

export interface CallFailure {
  message: string;
  /** A 409 or 404: trying again can't work, so reload and show the server's words. */
  stale: boolean;
}

export function callFailure(err: unknown, lead: string): CallFailure {
  const status = (err as { response?: { status?: number } } | null)?.response?.status;
  if (status === 409) return { stale: true, message: errorDetail(err, `${lead} The call changed since you opened it.`) };
  if (status === 404) return { stale: true, message: `${lead} The call is no longer there.` };
  return { stale: false, message: failureMessage(err, { lead }) };
}
