/**
 * The built tours and who each is for (IR-1392), read by `usePageTour` and Settings › Help. `roles` is
 * the outer gate and `also` narrows it with the sidebar's own question (`lib/access.ts`). Order is Help's.
 * `?tour=<key>` starts a tour seen or not.
 */
import type { TourStep } from "@/components/tour/types";
import { hasReviewWork, isCoordinator, pathFor, rolesFor } from "@/lib/access";
import { ROLES, type RoleName } from "@/lib/constants";
import type { ReviewAccess } from "@/types/auth";
import { PUBLISH_PARAM } from "@/features/publish/publishLink";

import { TOUR_PARAM, type TourKey } from "./tourKeys";

export interface TourReader {
  role: RoleName | null | undefined;
  reviewAccess?: ReviewAccess | null;
}

export const TAKE_AGAIN = "Settings › Help lists every tour, to take one again whenever you like.";

export function endWithTakeAgain(steps: TourStep[]): TourStep[] {
  const last = steps[steps.length - 1];
  if (last) steps[steps.length - 1] = { ...last, body: `${last.body} ${TAKE_AGAIN}` };
  return steps;
}

export interface PageTour {
  key: TourKey;
  page: string;
  label: string;
  href: string;
  roles: readonly RoleName[];
  also?: (reader: TourReader) => boolean;
}

const STUDENTS: readonly RoleName[] = [ROLES.STUDENT];
/** The sidebar also asks for review work. */
const REVIEWERS: readonly RoleName[] = [ROLES.ADVISER, ROLES.ITSO, ROLES.IERC, ROLES.KTTO, ROLES.RDCO];
/** The sidebar also asks for a coordinator. */
const OFFICES: readonly RoleName[] = [ROLES.RDCO, ROLES.ITSO, ROLES.IERC, ROLES.KTTO];

export const PAGE_TOURS: readonly PageTour[] = [
  { key: "discover", page: "Discover", label: "Discover tour", href: `/?${TOUR_PARAM}=discover`, roles: STUDENTS },
  { key: "publish", page: "Publish", label: "Publish tour", href: `/?${PUBLISH_PARAM}=new&${TOUR_PARAM}=publish`, roles: STUDENTS },
  { key: "library", page: "My Library", label: "My Library tour", href: `/records/mine?${TOUR_PARAM}=library`, roles: STUDENTS },
  { key: "ask", page: "Ask IRIS", label: "Ask IRIS tour", href: `/ai?${TOUR_PARAM}=ask`, roles: STUDENTS },
  { key: "calls", page: "Calls & Conferences", label: "Calls & Conferences tour", href: `/opportunities?${TOUR_PARAM}=calls`, roles: STUDENTS },
  { key: "guidelines", page: "Guidelines", label: "Guidelines tour", href: `${pathFor("guidelines")}?${TOUR_PARAM}=guidelines`, roles: STUDENTS },
  { key: "notifications", page: "Notifications", label: "Notifications tour", href: `/notifications?${TOUR_PARAM}=notifications`, roles: STUDENTS },
  {
    key: "reviews", page: "My Reviews", label: "My Reviews tour", href: `${pathFor("reviewQueue")}?${TOUR_PARAM}=reviews`,
    roles: REVIEWERS, also: (r) => hasReviewWork(r.reviewAccess),
  },
  {
    // Help finds a paper to open it on, else My Reviews (IR-1396).
    key: "review", page: "Review workspace", label: "Review workspace tour", href: pathFor("reviewQueue"),
    roles: REVIEWERS, also: (r) => hasReviewWork(r.reviewAccess),
  },
  {
    key: "office_console", page: "Office Console", label: "Office Console tour",
    href: `${pathFor("reviewOffice")}?${TOUR_PARAM}=office_console`,
    roles: OFFICES, also: (r) => isCoordinator(r.reviewAccess),
  },
  { key: "setup", page: "Setup", label: "Setup tour", href: `${pathFor("setup")}?${TOUR_PARAM}=setup`, roles: rolesFor("setup") },
  { key: "admin_users", page: "Users", label: "Users tour", href: `${pathFor("adminUsers")}?${TOUR_PARAM}=admin_users`, roles: rolesFor("adminUsers") },
  { key: "retention", page: "Retention", label: "Retention tour", href: `${pathFor("retention")}?${TOUR_PARAM}=retention`, roles: rolesFor("retention") },
  { key: "audit", page: "Audit Log", label: "Audit Log tour", href: `${pathFor("audit")}?${TOUR_PARAM}=audit`, roles: rolesFor("audit") },
];

export function tourOf(key: TourKey): PageTour | undefined {
  return PAGE_TOURS.find((t) => t.key === key);
}

function offered(tour: PageTour, reader: TourReader): boolean {
  const { role } = reader;
  return Boolean(role && tour.roles.includes(role) && (tour.also?.(reader) ?? true));
}

/** None for an account with no role yet. */
export function toursFor(reader: TourReader): PageTour[] {
  return PAGE_TOURS.filter((t) => offered(t, reader));
}

export function isTourFor(key: TourKey, reader: TourReader): boolean {
  const tour = tourOf(key);
  return Boolean(tour && offered(tour, reader));
}
