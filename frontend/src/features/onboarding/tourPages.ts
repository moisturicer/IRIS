/**
 * The guided tours that are built, and who each is for (IR-1392).
 *
 * One table, read by `usePageTour` (a tour starts only for its roles) and by
 * Settings › Help's Guided tours (each reader is listed only their own tours,
 * IR-1385 AC 2), so a role is offered and listed the same tours. A key in
 * `TOUR_KEYS` with no row here is offered to no one: the other roles' tours
 * get their rows as they are built (IR-1393, IR-1394).
 *
 * Order is Help's list order. `href` opens the page with `?tour=<key>`, which
 * starts the tour whether or not it was seen; a tour started that way goes
 * back to the list when it ends (IR-1384). Publish opens over Discover, as its
 * button there does; the dialog creates nothing until a file is chosen.
 */
import { pathFor } from "@/lib/access";
import { ROLES, type RoleName } from "@/lib/constants";
import { PUBLISH_PARAM } from "@/features/publish/publishLink";

import { TOUR_PARAM, type TourKey } from "./tourKeys";

export interface PageTour {
  key: TourKey;
  /** The page's name, as the sidebar gives it. */
  page: string;
  /** The tour's accessible name, which is also the card's dialog name. */
  label: string;
  href: string;
  roles: readonly RoleName[];
}

const STUDENTS: readonly RoleName[] = [ROLES.STUDENT];

export const PAGE_TOURS: readonly PageTour[] = [
  { key: "discover", page: "Discover", label: "Discover tour", href: `/?${TOUR_PARAM}=discover`, roles: STUDENTS },
  { key: "publish", page: "Publish", label: "Publish tour", href: `/?${PUBLISH_PARAM}=new&${TOUR_PARAM}=publish`, roles: STUDENTS },
  { key: "library", page: "My Library", label: "My Library tour", href: `/records/mine?${TOUR_PARAM}=library`, roles: STUDENTS },
  { key: "ask", page: "Ask IRIS", label: "Ask IRIS tour", href: `/ai?${TOUR_PARAM}=ask`, roles: STUDENTS },
  { key: "calls", page: "Calls & Conferences", label: "Calls & Conferences tour", href: `/opportunities?${TOUR_PARAM}=calls`, roles: STUDENTS },
  { key: "guidelines", page: "Guidelines", label: "Guidelines tour", href: `${pathFor("guidelines")}?${TOUR_PARAM}=guidelines`, roles: STUDENTS },
  { key: "notifications", page: "Notifications", label: "Notifications tour", href: `/notifications?${TOUR_PARAM}=notifications`, roles: STUDENTS },
];

/** The built tour under `key`, if there is one. */
export function tourOf(key: TourKey): PageTour | undefined {
  return PAGE_TOURS.find((t) => t.key === key);
}

/** The tours for `role`, in Help's order; none for an account with no role yet. */
export function toursFor(role: RoleName | null | undefined): PageTour[] {
  return role ? PAGE_TOURS.filter((t) => t.roles.includes(role)) : [];
}

/** Whether the tour under `key` is built and for `role`. */
export function isTourFor(key: TourKey, role: RoleName | null | undefined): boolean {
  return Boolean(role && tourOf(key)?.roles.includes(role));
}
