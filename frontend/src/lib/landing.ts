import { canAccess, hasReviewWork, pathFor } from "@/lib/access";
import type { RoleName } from "@/lib/constants";
import type { ReviewAccess } from "@/types/auth";

/**
 * System Admin: Users. Reviewers with work: My Reviews. Otherwise Discover (IR-534).
 *
 * `hasReviewWork` is the same reading the sidebar and `/review`'s guard use (IR-415), so they can't
 * disagree. Screen keys, never paths, so a deleted screen is a compile error (IR-201). The role stays the
 * outer gate.
 */
export function landingPathFor(user: {
  role_name: RoleName | null | undefined;
  review_access?: Pick<ReviewAccess, "my_reviews"> | null;
}): string {
  if (canAccess(user.role_name, "adminUsers")) return pathFor("adminUsers");
  if (canAccess(user.role_name, "reviewQueue") && hasReviewWork(user.review_access)) {
    return pathFor("reviewQueue");
  }
  // Discover is the floor: open to every authenticated role.
  return pathFor("discover");
}
