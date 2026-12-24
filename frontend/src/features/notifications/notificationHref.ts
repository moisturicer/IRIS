import type { Notification } from "@/types/notifications";

/** The page the server names (IR-765), else its Record, else nowhere. Bell and page share it. */
export function notificationHref(n: Pick<Notification, "record" | "target">): string | null {
  if (n.target) return n.target;
  return n.record != null ? `/records/${n.record}` : null;
}
