/**
 * What the Users page offers each viewer on each row (ADR-051 §4-5): a rendering hint mirroring the
 * server's rules. Nobody acts on a System Admin's account or their own row (IR-1077).
 */
import { ALL_ROLES, ROLES, STAFF_ROLES, type RoleName } from "@/lib/constants";

const AUTHOR_ROLES: readonly string[] = [ROLES.STUDENT, ROLES.ADVISER];

function isOffice(role: string): boolean {
  return (STAFF_ROLES as readonly string[]).includes(role);
}

export function rolesToOffer(viewer: string | null | undefined, target: string): RoleName[] {
  if (target === ROLES.SYSTEM_ADMIN) return [];
  if (viewer === ROLES.SYSTEM_ADMIN) return ALL_ROLES.filter((r) => r !== ROLES.SYSTEM_ADMIN);
  if (viewer === ROLES.RDCO && (target === "" || AUTHOR_ROLES.includes(target))) {
    return [ROLES.STUDENT, ROLES.ADVISER];
  }
  return [];
}

export function mayCoordinate(viewer: string | null | undefined, target: string): boolean {
  return viewer === ROLES.SYSTEM_ADMIN && isOffice(target);
}

export function mayLock(viewer: string | null | undefined, target: string): boolean {
  return viewer === ROLES.RDCO && target !== ROLES.SYSTEM_ADMIN;
}

export type RowAction = "change-role" | "coordinator" | "lock";

/** The viewer's own row carries none, and nothing is offered while the viewer's id is unknown. */
export function rowActions(
  viewer: string | null | undefined,
  viewerId: number | null | undefined,
  target: { id: number; role_name: string },
): RowAction[] {
  if (viewerId === null || viewerId === undefined || target.id === viewerId) return [];
  const actions: RowAction[] = [];
  if (rolesToOffer(viewer, target.role_name).length > 0) actions.push("change-role");
  if (mayCoordinate(viewer, target.role_name)) actions.push("coordinator");
  if (mayLock(viewer, target.role_name)) actions.push("lock");
  return actions;
}
