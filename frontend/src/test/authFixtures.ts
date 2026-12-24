/** Signed-in users and their tokens (IR-236), shared so two suites' fixtures don't drift. */
import { ROLES, type RoleName } from "@/lib/constants";
import type { User } from "@/types/auth";

/** A JWT the guard judges on `exp` alone; nothing in the browser verifies the signature (NFR-S4). */
export function makeToken(payload: Record<string, unknown>): string {
  const encode = (value: unknown) =>
    btoa(JSON.stringify(value)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  return `${encode({ alg: "HS256", typ: "JWT" })}.${encode(payload)}.signature`;
}

/** Seconds-since-epoch, which is the unit `exp` is in. */
const secondsFromNow = (offset: number) => Math.floor(Date.now() / 1000) + offset;

export function validToken(claims: Record<string, unknown> = {}): string {
  return makeToken({ user_id: 7, role_id: 3, exp: secondsFromNow(3600), ...claims });
}

export function expiredToken(claims: Record<string, unknown> = {}): string {
  return makeToken({ user_id: 7, role_id: 3, exp: secondsFromNow(-3600), ...claims });
}

/** A KTTO reviewer: may open the review queue and is not Django staff, so the role check really runs. */
export function makeUser(overrides: Partial<User> = {}): User {
  return {
    id: 7,
    email: "ktto@cit.edu",
    first_name: "Kay",
    middle_initial: "",
    last_name: "Tee",
    role: 3,
    role_name: ROLES.KTTO,
    is_staff: false,
    is_superuser: false,
    is_verified: true,
    is_locked: false,
    is_active: true,
    is_office_coordinator: false,
    consent_given: true,
    date_joined: "2026-01-05T00:00:00Z",
    college_name: "",
    department_name: "",
    course_name: "",
    ...overrides,
  };
}

/** The role whose landing page the fixtures above imply. */
export const FIXTURE_ROLE: RoleName = ROLES.KTTO;
