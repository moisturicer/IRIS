import keys from "./tourKeys.json";

/**
 * Which tours are built, and for whom, is `tourPages.ts`. The same closed list as the server's
 * `apps/accounts/tours.TOUR_KEYS`: `test_tours.py` holds `tourKeys.json` to it and `tourKeys.test.ts` holds
 * this list to the JSON. An unknown key is a 400, so the three move together.
 */
export const TOUR_KEYS = [
  "discover", "library", "ask", "calls", "guidelines", "notifications", "publish",
  "reviews", "review", "office_console", "setup", "admin_users", "retention", "audit",
] as const;

export type TourKey = (typeof TOUR_KEYS)[number];

/** For the drift test. */
export const TOUR_KEYS_JSON: readonly string[] = keys;

export const TOUR_PARAM = "tour";
