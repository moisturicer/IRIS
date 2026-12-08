/**
 * The guided tours that are built, and who each is for (IR-1392).
 *
 * One table, read by `usePageTour` (a tour starts only for its roles) and by
 * Settings › Help's Guided tours (each reader is listed only their own tours,
 * IR-1385 AC 2), so a role is offered and listed the same tours. A key in
 * `TOUR_KEYS` with no row here is offered to no one: the other roles' tours
 * got their rows as they were built (IR-1393 the reviewers', IR-1396 the
 * Review workspace's, IR-1394 RDCO's Setup and the System Admin's); every key
 * now has one.
 *
 * A row's `roles` is the outer gate; `also`, when present, narrows it with
 * what the server says about the reader, asking the sidebar's own question
 * (`lib/access.ts`), so a tour is never offered for a page the reader is not
 * shown.
 *
 * Order is Help's list order. `href` opens the page with `?tour=<key>`, which
 * starts the tour whether or not it was seen; a tour started that way goes
 * back to the list when it ends (IR-1384). Publish opens over Discover, as its
 * button there does; the dialog creates nothing until a file is chosen.
 */
import type { TourStep } from "@/components/tour/types";
import { hasReviewWork, isCoordinator, pathFor, rolesFor } from "@/lib/access";
import { ROLES, type RoleName } from "@/lib/constants";
import type { ReviewAccess } from "@/types/auth";
import { PUBLISH_PARAM } from "@/features/publish/publishLink";

import { TOUR_PARAM, type TourKey } from "./tourKeys";

/** Who a tour is offered to: the role, and what the server says of their review work. */
export interface TourReader {
  role: RoleName | null | undefined;
  reviewAccess?: ReviewAccess | null;
}

/** Ends each tour's last step: where it is taken again. */
export const TAKE_AGAIN = "Settings › Help lists every tour, to take one again whenever you like.";

/** The last step built says where the tour is taken again. */
export function endWithTakeAgain(steps: TourStep[]): TourStep[] {
  const last = steps[steps.length - 1];
  if (last) steps[steps.length - 1] = { ...last, body: `${last.body} ${TAKE_AGAIN}` };
  return steps;
}

export interface PageTour {
  key: TourKey;
  /** The page's name, as the sidebar gives it. */
  page: string;
  /** The tour's accessible name, which is also the card's dialog name. */
  label: string;
  href: string;
  roles: readonly RoleName[];
  /** Narrows `roles` by what the server says of the reader. */
  also?: (reader: TourReader) => boolean;
}

const STUDENTS: readonly RoleName[] = [ROLES.STUDENT];
/** My Reviews' roles (`SCREEN_ACCESS.reviewQueue`); the sidebar also asks for review work. */
const REVIEWERS: readonly RoleName[] = [ROLES.ADVISER, ROLES.ITSO, ROLES.IERC, ROLES.KTTO, ROLES.RDCO];
/** The Office Console's roles (`SCREEN_ACCESS.reviewOffice`); the sidebar also asks for a coordinator. */
const OFFICES: readonly RoleName[] = [ROLES.RDCO, ROLES.ITSO, ROLES.IERC, ROLES.KTTO];

export const PAGE_TOURS: readonly PageTour[] = [
  { key: "discover", page: "Discover", label: "Discover tour", href: `/?${TOUR_PARAM}=discover`, roles: STUDENTS },
  { key: "publish", page: "Publish", label: "Publish tour", href: `/?${PUBLISH_PARAM}=new&${TOUR_PARAM}=publish`, roles: STUDENTS },
  { key: "library", page: "My Library", label: "My Library tour", href: `/records/mine?${TOUR_PARAM}=library`, roles: STUDENTS },
  { key: "ask", page: "Ask IRIS", label: "Ask IRIS tour", href: `/ai?${TOUR_PARAM}=ask`, roles: STUDENTS },
  { key: "calls", page: "Calls & Conferences", label: "Calls & Conferences tour", href: `/opportunities?${TOUR_PARAM}=calls`, roles: STUDENTS },
  { key: "guidelines", page: "Guidelines", label: "Guidelines tour", href: `${pathFor("guidelines")}?${TOUR_PARAM}=guidelines`, roles: STUDENTS },
  { key: "notifications", page: "Notifications", label: "Notifications tour", href: `/notifications?${TOUR_PARAM}=notifications`, roles: STUDENTS },
  // The reviewers' (IR-1393).
  {
    key: "reviews", page: "My Reviews", label: "My Reviews tour", href: `${pathFor("reviewQueue")}?${TOUR_PARAM}=reviews`,
    roles: REVIEWERS, also: (r) => hasReviewWork(r.reviewAccess),
  },
  {
    // The workspace is /records/<id>: Help finds a paper to open it on, and
    // falls back to My Reviews (GuidedToursHelp). IR-1396.
    key: "review", page: "Review workspace", label: "Review workspace tour", href: pathFor("reviewQueue"),
    roles: REVIEWERS, also: (r) => hasReviewWork(r.reviewAccess),
  },
  {
    key: "office_console", page: "Office Console", label: "Office Console tour",
    href: `${pathFor("reviewOffice")}?${TOUR_PARAM}=office_console`,
    roles: OFFICES, also: (r) => isCoordinator(r.reviewAccess),
  },
  // RDCO's and the System Admin's (IR-1394), for the roles their pages are shown to.
  { key: "setup", page: "Setup", label: "Setup tour", href: `${pathFor("setup")}?${TOUR_PARAM}=setup`, roles: rolesFor("setup") },
  { key: "admin_users", page: "Users", label: "Users tour", href: `${pathFor("adminUsers")}?${TOUR_PARAM}=admin_users`, roles: rolesFor("adminUsers") },
  { key: "retention", page: "Retention", label: "Retention tour", href: `${pathFor("retention")}?${TOUR_PARAM}=retention`, roles: rolesFor("retention") },
  { key: "audit", page: "Audit Log", label: "Audit Log tour", href: `${pathFor("audit")}?${TOUR_PARAM}=audit`, roles: rolesFor("audit") },
];

/** The built tour under `key`, if there is one. */
export function tourOf(key: TourKey): PageTour | undefined {
  return PAGE_TOURS.find((t) => t.key === key);
}

function offered(tour: PageTour, reader: TourReader): boolean {
  const { role } = reader;
  return Boolean(role && tour.roles.includes(role) && (tour.also?.(reader) ?? true));
}

/** The tours for `reader`, in Help's order; none for an account with no role yet. */
export function toursFor(reader: TourReader): PageTour[] {
  return PAGE_TOURS.filter((t) => offered(t, reader));
}

/** Whether the tour under `key` is built and for `reader`. */
export function isTourFor(key: TourKey, reader: TourReader): boolean {
  const tour = tourOf(key);
  return Boolean(tour && offered(tour, reader));
}
