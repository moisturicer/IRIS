/** What the board, Call Requests and My Calls share (IR-765), so they behave alike. Every outcome is a toast. */
import { useCallback, useEffect, useState } from "react";

import { opportunitiesApi } from "@/api/opportunities";
import { Button } from "@/components/ui/Button";
import { FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import { useUIStore } from "@/store/ui.store";
import type { Opportunity } from "@/types/opportunities";

import { callFailure, type CallFailure } from "./callFailure";

export const posterOf = (o: Opportunity) => o.posted_by_name || "The Adviser";

export function useCallList(read: () => Promise<Opportunity[]>) {
  const [items,   setItems]   = useState<Opportunity[]>([]);
  const [loading, setLoading] = useState(true);
  const [failed,  setFailed]  = useState(false);

  const load = useCallback(() => {
    let cancelled = false;
    setLoading(true);
    setFailed(false);
    read()
      .then((rows) => { if (!cancelled) setItems(rows); })
      .catch(() => { if (!cancelled) setFailed(true); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [read]);

  useEffect(() => load(), [load]);

  /** Quiet re-read for a live hint (ADR-073). */
  const refresh = useCallback(() => {
    read().then(setItems).catch(() => { /* keep what is shown; focus or the next hint retries */ });
  }, [read]);

  return { items, setItems, loading, failed, load, refresh };
}

/**
 * A stale act shows the server's words, stays and reloads; anything else offers Try again when `retry` is
 * given.
 */
export function useReportCallFailure(reload: () => void) {
  const addToast = useUIStore((s) => s.addToast);
  return useCallback((err: unknown, lead: string, retry?: () => void): CallFailure => {
    const failure = callFailure(err, lead);
    addToast(failure.stale || !retry
      ? { type: "error", persist: true, message: failure.message }
      : { type: "error", message: failure.message, action: { label: "Try again", onClick: retry } });
    if (failure.stale) reload();
    return failure;
  }, [addToast, reload]);
}

export function useFeaturedToggle(onChanged: (call: Opportunity) => void, report: ReturnType<typeof useReportCallFailure>) {
  const addToast = useUIStore((s) => s.addToast);
  const [featuringId, setFeaturingId] = useState<number | null>(null);

  const toggle = async (target: Opportunity): Promise<void> => {
    setFeaturingId(target.id);
    try {
      const { data } = await opportunitiesApi.setFeatured(target.id, !target.is_featured);
      onChanged(data);
      addToast({ type: "success", message: data.is_featured ? `${data.title} is Featured.` : `${data.title} is no longer Featured.` });
    } catch (err) {
      report(err, `Could not change Featured on ${target.title}.`, () => void toggle(target));
    } finally {
      setFeaturingId(null);
    }
  };

  return { toggle, featuringId };
}

export function FeaturedToggle({ call, busy, onToggle, className }: {
  call: Opportunity; busy: boolean; onToggle: () => void; className?: string;
}) {
  return (
    <Button
      type="button"
      variant="ghost"
      size="sm"
      onClick={onToggle}
      disabled={busy}
      aria-pressed={call.is_featured}
      aria-label={`Featured: ${call.title}`}
      className={cn(FOCUS_RING, className)}
    >
      <i className={cn(call.is_featured ? "fas" : "far", "fa-star")} aria-hidden="true" />
      Featured
    </Button>
  );
}

/** The dialog closes either way; Try again repeats the delete already confirmed. */
export function useDeleteCall(onDeleted: (call: Opportunity) => void, report: ReturnType<typeof useReportCallFailure>) {
  const addToast = useUIStore((s) => s.addToast);
  const [deleting, setDeleting] = useState<Opportunity | null>(null);
  const [busy, setBusy] = useState(false);

  const run = async (target: Opportunity): Promise<void> => {
    setBusy(true);
    try {
      await opportunitiesApi.remove(target.id);
      onDeleted(target);
      addToast({ type: "success", message: `${target.title} deleted.` });
    } catch (err) {
      report(err, `Could not delete ${target.title}.`, () => void run(target));
    } finally {
      setBusy(false);
      setDeleting(null);
    }
  };

  return {
    deleting,
    busy,
    ask: setDeleting,
    cancel: () => setDeleting(null),
    confirm: () => { if (deleting && !busy) void run(deleting); },
  };
}
