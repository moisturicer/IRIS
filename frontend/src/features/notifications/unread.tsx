/**
 * What "unread" means, and how notifications are grouped and dated (IR-1137). Unread is not read and task
 * not ended: a resolved notification (ADR-069) is history.
 */
import { differenceInCalendarDays, formatDistanceToNowStrict, parseISO } from "date-fns";

import { cn, formatDate } from "@/lib/utils";
import type { Notification } from "@/types/notifications";

export const isUnread = (n: Notification) => !n.is_read && n.resolved_at == null;

/** Transparent otherwise, so text stays aligned. */
export function UnreadDot({ unread, className }: { unread: boolean; className?: string }) {
  return (
    <span
      aria-hidden
      className={cn("block w-2 h-2 shrink-0 rounded-full", unread ? "bg-accent" : "bg-transparent", className)}
    />
  );
}

export function UnreadWord({ unread }: { unread: boolean }) {
  return unread ? <span className="sr-only">Unread: </span> : null;
}

export function ResolvedPill({ label }: { label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-ink px-2.5 py-0.5 text-label font-semibold text-ink">
      <i className="fas fa-check text-3xs" aria-hidden />
      {label}
    </span>
  );
}

export function dayGroup(createdAt: string, now: Date): string {
  const days = differenceInCalendarDays(now, parseISO(createdAt));
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 7) return "This week";
  return "Earlier";
}

export function when(createdAt: string, now: Date): string {
  const date = parseISO(createdAt);
  return differenceInCalendarDays(now, date) <= 0
    ? formatDistanceToNowStrict(date, { addSuffix: true })
    : formatDate(createdAt, "d MMM");
}

export function groupByDay<T extends Notification>(items: T[], now: Date): { label: string; items: T[] }[] {
  const byDay = new Map<string, T[]>();
  for (const n of items) {
    const key = dayGroup(n.created_at, now);
    byDay.set(key, [...(byDay.get(key) ?? []), n]);
  }
  return [...byDay.entries()].map(([label, group]) => ({ label, items: group }));
}

export const GROUP_BAND =
  "mx-2 my-1.5 rounded-control bg-selected/60 px-3 py-1.5 text-small font-semibold text-ink-quiet";
