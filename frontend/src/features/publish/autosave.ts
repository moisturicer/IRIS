/**
 * Details saves itself (IR-833), one save at a time, latest values winning. Each save names the draft revision
 * it came from, so a stale view gets `409 stale_edit` and the hook stops rather than retrying. `payload` is what
 * can be saved now; `complete` is all Continue would send, and only it counts as saved.
 */
import { useCallback, useEffect, useRef, useState } from "react";

export type SaveStatus = "idle" | "saving" | "saved" | "unsaved" | "failed" | "conflict";

type Body = Record<string, unknown>;

const QUIET_MS = 1500;

export interface AutosaveInput {
  enabled:  boolean;
  payload:  Body;
  complete: Body;
  save:     (payload: Body) => Promise<void>;
}

export function isStaleEdit(err: unknown): boolean {
  const response = (err as { response?: { status?: number; data?: { code?: string } } })?.response;
  return response?.status === 409 && response.data?.code === "stale_edit";
}

const differs = (body: Body, saved: Map<string, string>) =>
  Object.entries(body).some(([key, value]) => saved.get(key) !== JSON.stringify(value ?? null));

export function useAutosave({ enabled, payload, complete, save }: AutosaveInput) {
  const [status, setStatus] = useState<Exclude<SaveStatus, "unsaved">>("idle");
  // What the server holds, field by field; empty until the draft is known.
  const saved = useRef<Map<string, string> | null>(null);
  const inFlight = useRef<Promise<void> | null>(null);
  const conflicted = useRef(false);
  const latest = useRef(payload);
  latest.current = payload;
  const saveRef = useRef(save);
  saveRef.current = save;

  /** The server now holds `body`: the draft as loaded, or a save made elsewhere. */
  const markSaved = useCallback((body: Body) => {
    const map = saved.current ?? new Map<string, string>();
    for (const [key, value] of Object.entries(body)) map.set(key, JSON.stringify(value ?? null));
    saved.current = map;
  }, []);

  /**
   * Save what can be saved now. True when it reached the server, or nothing
   * was waiting; false when the save failed or met a newer draft (IR-1312).
   */
  const saveNow = useCallback(async (): Promise<boolean> => {
    while (inFlight.current) await inFlight.current;
    if (conflicted.current) return false;
    const body = latest.current;
    if (!saved.current || !differs(body, saved.current)) return true;
    setStatus("saving");
    const attempt = (async () => {
      try {
        await saveRef.current(body);
        markSaved(body);
        setStatus("saved");
        return true;
      } catch (err) {
        if (isStaleEdit(err)) conflicted.current = true;
        setStatus(isStaleEdit(err) ? "conflict" : "failed");
        return false;
      }
    })();
    inFlight.current = attempt.then(() => undefined);
    try {
      return await attempt;
    } finally {
      inFlight.current = null;
    }
  }, [markSaved]);

  /** The fields of `complete` the server does not hold yet, such as one waiting for Continue. */
  const latestComplete = useRef(complete);
  latestComplete.current = complete;
  const unsavedFields = useCallback((): string[] => {
    const map = saved.current;
    if (map == null) return [];
    return Object.entries(latestComplete.current)
      .filter(([key, value]) => map.get(key) !== JSON.stringify(value ?? null))
      .map(([key]) => key);
  }, []);

  const text = JSON.stringify(payload);
  useEffect(() => {
    if (!enabled || conflicted.current || !saved.current || !differs(latest.current, saved.current)) return;
    const timer = setTimeout(() => void saveNow(), QUIET_MS);
    return () => clearTimeout(timer);
  }, [enabled, text, saveNow]);

  /**
   * Run the caller's own save in the queue: after any save under way, and with
   * none starting until it ends, so the two never name the same revision.
   */
  const exclusive = useCallback(async <R,>(task: () => Promise<R>): Promise<R> => {
    while (inFlight.current) await inFlight.current;
    const attempt = task();
    const settled = attempt.then(() => undefined, () => undefined);
    inFlight.current = settled;
    try {
      return await attempt;
    } finally {
      if (inFlight.current === settled) inFlight.current = null;
    }
  }, []);

  /** The caller's own save met a newer revision. */
  const conflict = useCallback(() => {
    conflicted.current = true;
    setStatus("conflict");
  }, []);

  /** The draft was reloaded: start again from what the server holds now. */
  const reset = useCallback((body: Body) => {
    conflicted.current = false;
    saved.current = null;
    markSaved(body);
    setStatus("idle");
  }, [markSaved]);

  const unsaved = saved.current != null && differs(complete, saved.current);
  const shown: SaveStatus = (status === "saved" || status === "idle") && unsaved ? "unsaved" : status;
  const isConflicted = useCallback(() => conflicted.current, []);
  return { status: shown, markSaved, saveNow, unsavedFields, isConflicted, exclusive, conflict, reset };
}
