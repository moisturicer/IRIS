import { Navigate, Outlet } from "react-router-dom";
import { useAuthStore } from "@/store/auth.store";
import { hasReviewWork, pathFor } from "@/lib/access";

/**
 * My Reviews for a user who has review work (IR-413). Inside `ProtectedRoute`, this narrows by the
 * server's `review_access.my_reviews`: an Adviser with no advisees goes to Discover, not an empty queue.
 * A redirect, not the forbidden screen. UX only; the queue endpoint scopes every row.
 */
export function ReviewAccessRoute() {
  const reviewAccess = useAuthStore((s) => s.user?.review_access);
  if (!hasReviewWork(reviewAccess)) return <Navigate to={pathFor("discover")} replace />;
  return <Outlet />;
}
