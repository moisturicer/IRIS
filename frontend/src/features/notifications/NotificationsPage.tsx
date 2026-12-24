/**
 * The full feed, grouped by day, with an Unread filter. A notification whose task ended (`resolved_at`,
 * set by the server) is history and never counted unread. A record's notification is a link that marks it
 * read. Days are in the viewer's time zone (IR-1137).
 */
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { notificationsApi } from "@/api/notifications";
import { notificationHref } from "./notificationHref";
import { failureMessage } from "@/lib/readFailure";
import { useNotificationsStore } from "@/store/notifications.store";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Skeleton";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import type { Notification } from "@/types/notifications";
import { SELECTED_SEGMENT } from "@/components/ui/highlightRoles";
import { GROUP_BAND, groupByDay, isUnread, ResolvedPill, UnreadDot, UnreadWord, when } from "./unread";
import { notificationsTourSteps, TOUR_TARGETS } from "@/features/onboarding/studentTours";
import { usePageTour } from "@/features/onboarding/usePageTour";

// Inset, or the list's overflow-hidden frame clips the ring.
const FOCUS_RING_INSET = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-focus";

const FAILED_LEAD = "Couldn't update your notifications.";

type Filter = "all" | "unread";

export default function NotificationsPage() {
  const { markRead, markAllRead } = useNotificationsStore();
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  // A failed load is not an empty inbox (IR-745).
  const [loadFailed, setLoadFailed] = useState(false);
  const [loadError, setLoadError] = useState<unknown>(null);
  const [filter, setFilter] = useState<Filter>("all");
  // Said, or the row would look read while the server holds it unread.
  const [actionError, setActionError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    notificationsApi
      .list()
      .then(({ data }) => {
        setNotifications(data.results ?? data);
        setLoadFailed(false);
      })
      .catch((error: unknown) => { setLoadFailed(true); setLoadError(error); })
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const setRead = (id: number) => {
    markRead(id);
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  const handleMarkRead = async (id: number) => {
    try {
      await notificationsApi.markRead(id);
      setRead(id);
      setActionError(null);
    } catch (error) {
      setActionError(failureMessage(error, { lead: FAILED_LEAD }));
    }
  };

  // Navigate first: a failed read flag re-syncs on the next load.
  const handleOpen = (n: Notification) => {
    if (n.is_read) return;
    setRead(n.id);
    notificationsApi.markRead(n.id).catch(() => undefined);
  };

  const handleMarkAllRead = async () => {
    try {
      await notificationsApi.markAllRead();
      markAllRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setActionError(null);
    } catch (error) {
      setActionError(failureMessage(error, { lead: FAILED_LEAD }));
    }
  };

  const unreadCount = notifications.filter(isUnread).length;
  // The student's first-visit tour (IR-1342), once the feed has been read.
  const tour = usePageTour("notifications", { ready: !loading, steps: notificationsTourSteps() });

  const groups = useMemo(() => {
    const now = new Date();
    const shown = filter === "unread" ? notifications.filter(isUnread) : notifications;
    return groupByDay(shown, now).map((g) => ({ ...g, now }));
  }, [notifications, filter]);

  const filterButton = (value: Filter, label: string) => (
    <button
      type="button"
      aria-pressed={filter === value}
      onClick={() => setFilter(value)}
      className={cn(
        "min-h-8 touch:min-h-11 px-3 rounded-control text-small font-semibold inline-flex items-center gap-1.5",
        COLOUR_TRANSITION,
        FOCUS_RING,
        filter === value ? SELECTED_SEGMENT : "text-ink-quiet hover:text-ink",
      )}
    >
      {label}
      {value === "unread" && (
        <>
          {" "}
          <span className="tabular-nums opacity-80">{unreadCount}</span>
        </>
      )}
    </button>
  );

  return (
    <div>
      {tour}
      <PageHeader
        title="Notifications"
        description="Updates on your records and reviews. Select one to go to its record."
        actions={
          <Button id={TOUR_TARGETS.notifications.markAll} variant="outline" size="sm" onClick={handleMarkAllRead} disabled={unreadCount === 0}>
            <i className="fas fa-check-double mr-2" aria-hidden />
            Mark all as read
          </Button>
        }
      />

      {actionError && (
        <p role="alert" className="mb-section-sm text-small font-medium text-accent">
          {actionError}
        </p>
      )}

      {!loading && !loadFailed && notifications.length > 0 && (
        <div
          id={TOUR_TARGETS.notifications.show}
          role="group"
          aria-label="Show"
          className="inline-flex gap-0.5 p-0.5 mb-section-sm rounded-card bg-selected border border-divider"
        >
          {filterButton("all", "All")}
          {filterButton("unread", "Unread")}
        </div>
      )}

      <div id={TOUR_TARGETS.notifications.feed} className="bg-surface rounded-card border border-divider overflow-hidden">
        {loading ? (
          <Skeleton onRetry={load} />
        ) : loadFailed ? (
          <EmptyState
            tone="error"
            icon="fa-circle-exclamation"
            title="Couldn't load your notifications"
            message={failureMessage(loadError)}
            action={<Button variant="outline" size="sm" onClick={load}>Try again</Button>}
          />
        ) : notifications.length === 0 ? (
          <EmptyState icon="fa-bell-slash" title="No notifications yet." />
        ) : groups.length === 0 ? (
          <EmptyState
            icon="fa-check"
            title="You're up to date"
            message="New review activity on your papers appears here."
            action={<Button variant="outline" size="sm" onClick={() => setFilter("all")}>Show all</Button>}
          />
        ) : (
          <div className="pb-1.5">
            {groups.map(({ label, items, now }, i) => (
              <section key={label} aria-labelledby={`notif-group-${i}`}>
                <h2 id={`notif-group-${i}`} className={cn(GROUP_BAND, "mt-1.5")}>
                  {label}
                </h2>
                <ul className="divide-y divide-divider">
                  {items.map((n) => (
                    <NotificationRow
                      key={n.id}
                      n={n}
                      time={when(n.created_at, now)}
                      onOpen={() => handleOpen(n)}
                      onMarkRead={() => handleMarkRead(n.id)}
                    />
                  ))}
                </ul>
              </section>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

interface RowProps {
  n: Notification;
  time: string;
  onOpen: () => void;
  onMarkRead: () => void;
}

function NotificationRow({ n, time, onOpen, onMarkRead }: RowProps) {
  const resolved = n.resolved_at != null;
  const href = notificationHref(n);
  const unread = isUnread(n);

  const body = (
    <>
      <UnreadDot unread={unread} className="mt-2" />

      <div className="flex-1 min-w-0">
        <span
          className={cn(
            "block break-words text-body",
            unread ? "text-ink font-medium" : "text-ink-quiet",
          )}
        >
          <UnreadWord unread={unread} />
          {n.message}
        </span>
        <span className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-small text-ink-quiet">
          <time dateTime={n.created_at}>{time}</time>
          {/* The server's words (ADR-069). */}
          {resolved && <ResolvedPill label={n.resolved_label} />}
        </span>
      </div>
    </>
  );

  if (href != null) {
    return (
      <li>
        <Link
          to={href}
          onClick={onOpen}
          className={cn(
            "group flex items-start gap-3 px-5 py-4 hover:bg-selected",
            COLOUR_TRANSITION,
            FOCUS_RING_INSET,
          )}
        >
          {body}
          <i
            className="fas fa-chevron-right self-center shrink-0 text-small text-ink-quiet group-hover:text-ink-quiet"
            aria-hidden
          />
        </Link>
      </li>
    );
  }

  return (
    <li className="flex items-start gap-3 px-5 py-4">
      {body}
      {unread && (
        <button
          type="button"
          onClick={onMarkRead}
          aria-label="Mark as read"
          title="Mark as read"
          className={cn(
            "w-9 h-9 touch:w-11 touch:h-11 shrink-0 self-center rounded-control flex items-center justify-center text-ink-quiet hover:bg-selected hover:text-ink",
            COLOUR_TRANSITION,
            FOCUS_RING,
          )}
        >
          <i className="fas fa-check text-small" aria-hidden />
        </button>
      )}
    </li>
  );
}
