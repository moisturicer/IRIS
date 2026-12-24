/**
 * Who may reach which screen (IR-160).
 *
 * **One map, three consumers.** `router/index.tsx` reads `rolesFor()` to gate a
 * route; `components/layout/Sidebar.tsx` reads `navFor()` to build the menu;
 * and the login screen reads `canOpenPath()` to decide whether the page saved
 * before sign-in is one the new account may open (IR-1207).
 * Before this file they decided separately -- the sidebar from Django's
 * `is_staff` flag, the router from application role names -- and disagreed:
 * migration `accounts/0005` set `is_staff = True` on all four office roles, so
 * ITSO and IERC were *shown* Role Requests and Audit Log and then bounced with a
 * 403 by the router. A nav item the user cannot open is a defect that only
 * appears for the roles nobody happens to test as, and there are six of them.
 *
 * Deriving the nav from the same map makes that class of bug unrepresentable:
 * a link cannot exist without a matching gate.
 *
 * **This is UX, not security.** `ProtectedRoute`'s own docstring already says
 * so, and it stays true: the Django API is the enforcement boundary
 * (`core/permissions.py`, and IR-165 for the role checks behind it). Hiding a
 * nav item is a courtesy. If a user reaches a forbidden route by URL, the server
 * refuses and the UI shows the forbidden state -- it does not pretend the route
 * is absent.
 *
 * Source of truth: `docs/ui-ux/02-information-architecture.md` section 5, as
 * amended 2026-09-06. Asserted by `access.test.ts`.
 */
import { matchPath } from "react-router-dom";
import { ROLES, type RoleName } from "./constants";

const EVERYONE: RoleName[] = [
  ROLES.STUDENT, ROLES.ADVISER, ROLES.RDCO, ROLES.ITSO, ROLES.IERC, ROLES.KTTO, ROLES.SYSTEM_ADMIN,
];

/**
 * Who posts Calls for papers: RDCO and Advisers (`OPPORTUNITY_POSTER_ROLES`,
 * ADR-050). Only the route to their own Calls uses it; the board's buttons
 * come from the server's `can_*` flags.
 */
const CALL_POSTERS: RoleName[] = [ROLES.RDCO, ROLES.ADVISER];

/** The research navigation; System Admin uses its own Administration section. */
const RESEARCH_ROLES = EVERYONE.filter((role) => role !== ROLES.SYSTEM_ADMIN);

/**
 * Student and Adviser. The SRS names the actor of "Create IP Disclosure Draft"
 * and "Submit Record for Review" as *Record Owner (Student or Adviser)*.
 * Excludes the clearing offices, which must not author what they later clear,
 * and RDCO, which performs both intake and final review -- authoring would mean
 * reviewing its own record at two of the three gates. RDCO files on behalf of
 * others through Import Records instead.
 */
const AUTHORS: RoleName[] = [ROLES.STUDENT, ROLES.ADVISER];

/** Everyone who decides something about a record at some stage. */
const REVIEWERS: RoleName[] = [
  ROLES.ADVISER, ROLES.RDCO, ROLES.ITSO, ROLES.IERC, ROLES.KTTO,
];

/**
 * RDCO alone. This replaces `REQUEST_QUEUE_ROLES`, which was named for the
 * download/delete queues but had grown to gate user management, role requests,
 * the audit log and active sessions -- and admitted KTTO, a technology-transfer
 * office with no reason to administer accounts.
 */
const COORDINATOR: RoleName[] = [ROLES.RDCO];

/** The four offices (`IsStaff` on the server). Not the Adviser, who has no office. */
const OFFICES: RoleName[] = [ROLES.RDCO, ROLES.ITSO, ROLES.IERC, ROLES.KTTO];
/** The System Admin alone: the Audit Log (ADR-051 §3, IR-781). */
const SYSTEM_ADMIN: RoleName[] = [ROLES.SYSTEM_ADMIN];

/**
 * The sidebar's groups (IR-413, spec §4.1). "Main" is one short, unlabelled
 * list with Discover for every role; "RDCO" groups office coordination.
 * "Administration" is the System Admin's group. The five
 * sections before IR-413 (Research Exploration, IP Management, Review Queue,
 * Tools, Administration) made a one-item "Tools" heading the commonest sight.
 */
export type NavSectionName = "Main" | "Adviser" | "ITSO" | "IERC" | "KTTO" | "RDCO" | "Administration";

/**
 * A nav entry's section may be "Role": listed under a heading named for the
 * user's own role (IR-1337), so a reviewer's My Reviews sits with their role's
 * other pages -- under Adviser, ITSO, IERC or KTTO, or first in RDCO's group.
 * A role with no group of its own keeps it in the main list.
 */
type NavSectionSpec = NavSectionName | "Role";

const ROLE_SECTION: Partial<Record<RoleName, NavSectionName>> = {
  [ROLES.ADVISER]: "Adviser",
  [ROLES.ITSO]: "ITSO",
  [ROLES.IERC]: "IERC",
  [ROLES.KTTO]: "KTTO",
  [ROLES.RDCO]: "RDCO",
};

interface ScreenDef {
  /** Route path, as registered in `router/index.tsx`. */
  path: string;
  roles: RoleName[];
  /** Present only for screens that appear in the sidebar. */
  nav?: {
    label: string;
    icon: string;
    section: NavSectionSpec;
    /**
     * Narrows who sees the sidebar item, never who may open the route: a
     * role outside it can still reach the screen by link or redirect.
     */
    onlyFor?: readonly RoleName[];
    /**
     * Shown only when the server says the user has review work
     * (`review_access.my_reviews`, IR-415). The role stays the outer gate;
     * this narrows it, so an Adviser with no advisees sees no My Reviews.
     */
    needsReviewAccess?: true;
    /**
     * Listed under another screen's row instead of in the list itself (IR-1085,
     * D5). The row hangs from its parent: with no parent in the list there is
     * nothing to hang from, so a child is left out too. A `ScreenKey`, typed as
     * a string only because `ScreenKey` is derived from the map this describes.
     */
    parent?: string;
    /**
     * Shown only to an office coordinator (`review_access.is_coordinator`).
     * Narrows the role like `needsReviewAccess`, never the route.
     */
    needsCoordinator?: true;
    /** Shown only while UniLink is switched on (IR-1458, `unilink.store.ts`). */
    needsUniLink?: true;
  };
}

/**
 * Ask IRIS's nav icon: not a Font Awesome class but the brand's speech bubble,
 * which the sidebar draws (IR-1098, audit VIS-08). No other row uses a bubble.
 */
export const ASK_IRIS_ICON = "ask-iris";

export const SCREEN_ACCESS = {
  // --- open to every authenticated role ---------------------------------
  discover:      { path: "/",              roles: EVERYONE,
                   nav: { label: "Discover", icon: "fa-compass", section: "Main" } },
  ai:            { path: "/ai",            roles: EVERYONE,
                   nav: { label: "Ask IRIS", icon: ASK_IRIS_ICON, section: "Main", onlyFor: RESEARCH_ROLES } },
  // What a project is missing and who has it (ADR-082). Off by default: the
  // sidebar lists it, and `UniLinkRoute` opens it, only while the server has it on.
  unilink:       { path: "/unilink",       roles: EVERYONE,
                   nav: { label: "UniLink", icon: "fa-link", section: "Main", onlyFor: RESEARCH_ROLES, needsUniLink: true } },
  library:       { path: "/records/mine",  roles: EVERYONE,
                   nav: { label: "My Library", icon: "fa-bookmark", section: "Main", onlyFor: RESEARCH_ROLES } },
  // A link of its own with the unread count, for every role. It replaced the
  // bell that shared the sidebar's header with the logo and the collapse
  // button. Phones keep the bell in their top bar, where the drawer is hidden.
  notifications: { path: "/notifications", roles: EVERYONE,
                   nav: { label: "Notifications", icon: "fa-bell", section: "Main" } },
  // Profile and Settings live in the account menu in the sidebar's user block
  // (IR-413, spec §4.2), not in the nav list. Profile (who you are) and
  // Settings (your account) are separate pages since IR-933. Help is a section
  // of Settings (IR-1245); `/help` is a redirect (`router/redirects.tsx`).
  profile:       { path: "/profile",       roles: EVERYONE },
  // Another person's Profile (IR-700), opened by clicking their name. Who may be
  // opened is the server's decision: a hidden account answers 404.
  person:        { path: "/people/:id",    roles: EVERYONE },
  settings:      { path: "/settings",      roles: EVERYONE },
  // Reached from Discover and the queues, never from the nav. Which *records*
  // are visible is the server's decision (IR-153), not this map's, and what a
  // viewer may do there is the capabilities adapter's (IR-411). The documents
  // and edit pages became its Files section and Edit details dialog; their
  // URLs are redirects (`router/redirects.tsx`).
  paper:         { path: "/records/:id",           roles: EVERYONE },

  // --- authoring ---------------------------------------------------------
  // Not a sidebar item and not really a screen any more: `/records/add`
  // redirects to the Publish dialog (IR-408), which every author reaches from
  // Discover's Publish button now that Discover is everyone's home (IR-534).
  // Who sees Publish, My Library's research tabs and Help's publishing
  // section is the server's `can_author` (`canAuthor()`, IR-1096), not this
  // entry; it remains only as the screen map's record of the redirect, and
  // spec §4.2 renames it `publish`, which no ticket has done yet.
  submit:     { path: "/records/add",       roles: AUTHORS },

  // --- review ------------------------------------------------------------
  // One queue, three filters (IR-143). Approved and Declined were separate nav
  // entries and separate pages differing only by endpoint; they are now
  // `?status=` on this screen, so the sidebar stops implying three destinations
  // for one job. Named My Reviews since IR-268; the sidebar shows it only to a
  // user with review work, and `/review` sends anyone else to Discover
  // (IR-413, `ReviewAccessRoute`).
  reviewQueue: { path: "/review",  roles: REVIEWERS,
                 nav: { label: "My Reviews", icon: "fa-list-check", section: "Role",
                        needsReviewAccess: true } },

  // The coordinator's console (IR-623). The sidebar lists it only for a
  // coordinator; the server refuses anyone else. Nested under My Reviews in the
  // sidebar (IR-1085, D5), at the address it always had.
  reviewOffice: { path: "/review/office", roles: OFFICES,
                  nav: { label: "Office Console", icon: "fa-users-gear", section: "Role",
                         parent: "reviewQueue", needsCoordinator: true } },

  // An Adviser's own proposal Templates (ADR-063 decision 8, IR-975). Only
  // the Adviser's; the server refuses anyone else, RDCO included.
  myTemplates: { path: "/my-templates", roles: [ROLES.ADVISER],
                 nav: { label: "My Templates", icon: "fa-file-lines", section: "Role" } },

  // Declared after My Reviews because the sidebar lists entries in
  // declaration order, and spec §4.1 puts it last in the main list.
  opportunities: { path: "/opportunities", roles: EVERYONE,
                   nav: { label: "Calls & Conferences", icon: "fa-bullhorn", section: "Main", onlyFor: RESEARCH_ROLES } },
  // What each record type needs and its Templates (ADR-063 decision 7, IR-974).
  // Anyone signed in may open it; the sidebar lists it last in Main for every
  // role but the System Admin, whose sidebar is its administration (ADR-063
  // amendment 2026-11-19).
  guidelines:    { path: "/guidelines", roles: EVERYONE,
                   nav: { label: "Guidelines", icon: "fa-book", section: "Main", onlyFor: RESEARCH_ROLES } },
  // A poster's own Calls in every status (IR-765), reached from the board.
  myCalls:       { path: "/opportunities/mine", roles: CALL_POSTERS },

  // --- RDCO coordination (ADR-051, IR-783) ----------------------------
  importRecords: { path: "/records/import", roles: COORDINATOR,
                 nav: { label: "Import Records", icon: "fa-file-import", section: "RDCO" } },
  users:         { path: "/rdco/users", roles: COORDINATOR,
                 nav: { label: "Users", icon: "fa-users", section: "RDCO" } },
  roleRequests:  { path: "/rdco/role-requests", roles: COORDINATOR,
                 nav: { label: "Role Requests", icon: "fa-user-check", section: "RDCO" } },
  downloadRequests: { path: "/rdco/download-requests", roles: COORDINATOR,
                 nav: { label: "Download Requests", icon: "fa-download", section: "RDCO" } },
  // ADR-050 decision 8 and ADR-051: Advisers' Calls waiting for RDCO (IR-765).
  callRequests:  { path: "/rdco/call-requests", roles: COORDINATOR,
                 nav: { label: "Call Requests", icon: "fa-bullhorn", section: "RDCO" } },
  deleteRequests: { path: "/rdco/delete-requests", roles: COORDINATOR,
                 nav: { label: "Delete Requests", icon: "fa-trash-alt", section: "RDCO" } },
  // "Also published in" entries waiting for RDCO (IR-1387, ADR-076).
  publicationEntries: { path: "/rdco/publication-entries", roles: COORDINATOR,
                 nav: { label: "Publication Entries", icon: "fa-book-open", section: "RDCO" } },
  // One page for RDCO and the System Admin (IR-693, decision 2026-11-15), each
  // reaching it from their own section.
  reportedComments: { path: "/moderation/comments", roles: COORDINATOR,
                 nav: { label: "Reported Comments", icon: "fa-flag", section: "RDCO" } },
  // Workflow analytics (IR-626): every office's figures, read by RDCO alone
  // in its own section since IR-1216 (ADR-043 amendment 2026-11-18). It was
  // under My Reviews for every office; `/review/analytics` redirects here.
  reviewAnalytics: { path: "/rdco/analytics", roles: COORDINATOR,
                 nav: { label: "Workflow Analytics", icon: "fa-chart-column", section: "RDCO" } },
  // ADR-063 decision 9 (IR-971, IR-972): RDCO's Setup, each record type's
  // Requirements & Templates, and the Notice (`?section=notice`), which was the
  // Notices page (IR-800). Every RDCO account; the server refuses anyone else.
  // An old `/notices` link redirects (router/redirects.tsx).
  setup:         { path: "/rdco/setup", roles: COORDINATOR,
                 nav: { label: "Setup", icon: "fa-sliders", section: "RDCO" } },

  // Both roles use the same Users page, with distinct addresses and server permissions.
  adminUsers:    { path: "/admin/users", roles: SYSTEM_ADMIN,
                 nav: { label: "Users", icon: "fa-users", section: "Administration" } },
  audit:         { path: "/admin/audit", roles: SYSTEM_ADMIN,
                 nav: { label: "Audit Log", icon: "fa-clipboard-list", section: "Administration" } },
  // ADR-051 §8: the System Admin confirms or rejects account deletions (IR-788).
  accountDeletionRequests: { path: "/admin/account-deletion-requests", roles: SYSTEM_ADMIN,
                 nav: { label: "Account Deletions", icon: "fa-user-slash", section: "Administration" } },
  // The Reported comments page above, shared (IR-693).
  adminReportedComments: { path: "/moderation/comments", roles: SYSTEM_ADMIN,
                 nav: { label: "Reported Comments", icon: "fa-flag", section: "Administration" } },
  // ADR-051 §3 and §19: the System Admin sets retention periods (IR-795).
  retention:     { path: "/admin/retention", roles: SYSTEM_ADMIN,
                 nav: { label: "Retention", icon: "fa-clock-rotate-left", section: "Administration" } },
  // Research performance by college and department, counts only (IR-1388).
  researchPerformance: { path: "/admin/research-performance", roles: SYSTEM_ADMIN,
                 nav: { label: "Research Performance", icon: "fa-chart-column", section: "Administration" } },
} as const satisfies Record<string, ScreenDef>;

export type ScreenKey = keyof typeof SCREEN_ACCESS;

export const ALL_SCREENS = Object.keys(SCREEN_ACCESS) as ScreenKey[];

/** The roles permitted on a screen -- pass straight to `ProtectedRoute`. */
export function rolesFor(key: ScreenKey): RoleName[] {
  return SCREEN_ACCESS[key].roles as unknown as RoleName[];
}

/**
 * The route a screen is registered at.
 *
 * Exists so nothing outside this file writes a path string of its own. Before
 * IR-201, `roleDashboard.ts` (now `landing.ts`) kept its own copy of the login landing paths and
 * still pointed at `/review/pending` long after IR-143 replaced it with
 * `/review` — four of the six roles 404'd immediately after signing in, and
 * nothing caught it, because a hand-written string cannot be checked against
 * the router. Ask for a `ScreenKey` and the compiler does that work.
 */
export function pathFor(key: ScreenKey): string {
  return SCREEN_ACCESS[key].path;
}

/** `/unilink/<id>`: one of your own submissions. */
export function submissionPath(id: string): string {
  return `${SCREEN_ACCESS.unilink.path}/${id}`;
}

/** `/people/<id>`: where a person's name leads. */
export function personPath(id: number): string {
  return SCREEN_ACCESS.person.path.replace(":id", String(id));
}

export function canAccess(role: RoleName | null | undefined, key: ScreenKey): boolean {
  if (!role) return false;
  return (SCREEN_ACCESS[key].roles as readonly RoleName[]).includes(role);
}

/**
 * May this role open this address (IR-1207)? Used by the login screen to
 * decide whether to send a person back to the page saved before sign-in,
 * which may be a page of the account that signed out.
 *
 * Read from the same table the route guards read, matched the way the router
 * matches: a screen whose path has no `:param` outranks one that only matches
 * through a parameter, so `/records/import` is RDCO's import screen, not a
 * paper whose id is "import". An address no screen names is left to the
 * router (a retired address redirects, an unknown one says Not Found), so it
 * answers true. UX only, like every check here: the API decides.
 */
export function canOpenPath(role: RoleName | null | undefined, address: string): boolean {
  if (!role) return false;
  const pathname = address.split(/[?#]/, 1)[0];
  const matches = ALL_SCREENS.filter((key) => matchPath({ path: SCREEN_ACCESS[key].path, end: true }, pathname));
  if (matches.length === 0) return true;
  const exact = matches.filter((key) => !SCREEN_ACCESS[key].path.includes(":"));
  return (exact.length > 0 ? exact : matches).some((key) => canAccess(role, key));
}

export interface NavEntry {
  key: ScreenKey;
  to: string;
  label: string;
  icon: string;
  section: NavSectionName;
  /** The entry this one is listed under, when it is nested (IR-1085). */
  parent?: ScreenKey;
}

/** The slice of `/users/me/`'s `review_access` the sidebar reads. */
export interface NavReviewAccess {
  my_reviews: boolean;
  is_coordinator?: boolean;
}

/**
 * Every nav entry this role may open, by section in the sidebar's order, then
 * in declaration order.
 *
 * Sections are not listed separately: a section exists for a role exactly when
 * it has an entry here, which is what keeps an empty "Administration" heading
 * off a student's screen without a second rule to maintain.
 *
 * `reviewAccess` is the user's own `review_access` from `/users/me/`. An entry
 * marked `needsReviewAccess` is left out unless it says `my_reviews`; a
 * missing object counts as no review work, the same answer the route guard
 * gives, so the link and the page cannot disagree. `needsCoordinator` reads
 * `is_coordinator` the same way.
 *
 * A nested entry (`parent`, IR-1085) comes right after its parent's entry and
 * only while that parent is in the list. Callers group by `parent`.
 */
export function navFor(
  role: RoleName | null | undefined,
  reviewAccess?: NavReviewAccess | null,
  uniLinkOn = false,
): NavEntry[] {
  if (!role) return [];
  const entries = ALL_SCREENS.flatMap((key) => {
    const def = SCREEN_ACCESS[key];
    if (!("nav" in def) || !def.nav) return [];
    if (!canAccess(role, key)) return [];
    const { onlyFor, needsReviewAccess, needsCoordinator, needsUniLink, ...item } = def.nav as NonNullable<ScreenDef["nav"]>;
    if (onlyFor && !onlyFor.includes(role)) return [];
    if (needsReviewAccess && !hasReviewWork(reviewAccess)) return [];
    if (needsCoordinator && !isCoordinator(reviewAccess)) return [];
    if (needsUniLink && !uniLinkOn) return [];
    const section = item.section === "Role" ? ROLE_SECTION[role] ?? "Main" : item.section;
    return [{ key, to: def.path, ...item, section } as NavEntry];
  });
  // A child with no parent in the list has nothing to hang from. Grouped in
  // the sidebar's section order, so this list reads as the sidebar does now
  // that a role's review pages sit in its own group (IR-1337); the sort is
  // stable, so each section keeps declaration order.
  return entries
    .filter((entry) => !entry.parent || entries.some((other) => other.key === entry.parent))
    .sort((a, b) => NAV_SECTION_ORDER.indexOf(a.section) - NAV_SECTION_ORDER.indexOf(b.section));
}

/**
 * Whether the server says this user has review work (IR-415's
 * `review_access.my_reviews`). The one reading of the flag, shared by the
 * sidebar and `ReviewAccessRoute`.
 */
export function hasReviewWork(reviewAccess?: { my_reviews: boolean } | null): boolean {
  return reviewAccess?.my_reviews === true;
}

/**
 * Whether the server says this user coordinates an office (`is_coordinator`).
 * The one reading of the flag, shared by the sidebar's Office console entry and
 * My Reviews' own console link, so the two cannot disagree (IR-1085).
 */
export function isCoordinator(reviewAccess?: { is_coordinator?: boolean } | null): boolean {
  return reviewAccess?.is_coordinator === true;
}

/**
 * Whether the server says this user may author a record (`can_author` on
 * `/users/me/`, IR-1096). Publish, and My Library's research tabs, read this
 * and nothing else: the client does not turn a role name into an answer, so
 * what the page offers is what `IsAuthor` will accept. Missing counts as no,
 * like the other flags, so a payload that predates it offers nothing.
 */
export function canAuthor(user?: { can_author?: boolean } | null): boolean {
  return user?.can_author === true;
}

/** The sidebar's section order. */
export const NAV_SECTION_ORDER: NavSectionName[] = ["Main", "Adviser", "ITSO", "IERC", "KTTO", "RDCO", "Administration"];
