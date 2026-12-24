import { useAuth } from "@/hooks/useAuth";

import { PersonProfileView, type ProfileSubject } from "./PersonProfileView";
import { useOwnProfileLists } from "./usePersonProfile";

/**
 * Your own Profile (IR-933): a preview of what others see, through the shared view (IR-948). Editing is in
 * Settings (IR-1304). Empty fields are left out and the email is never printed.
 */
export default function ProfilePage() {
  const { user } = useAuth();
  const lists = useOwnProfileLists(user?.id ?? null);
  if (!user) return null;

  // Optional on `User`.
  const profile: ProfileSubject = {
    first_name:         user.first_name,
    middle_initial:     user.middle_initial,
    last_name:          user.last_name,
    role_label:         user.role_name ?? "",
    college_name:       user.college_name,
    department_name:    user.department_name,
    course_name:        user.course_name,
    bio:                user.bio ?? "",
    research_interests: user.research_interests ?? [],
    photo_url:          user.photo_url ?? null,
  };

  return (
    <div className="max-w-4xl space-y-6">
      <p
        role="note"
        className="flex flex-wrap items-center gap-2 rounded-card border border-divider bg-selected px-4 py-2 text-small text-ink-quiet"
      >
        <i className="fas fa-eye" aria-hidden />
        <span>This is how other IRIS accounts see your profile. Change it in Settings.</span>
      </p>

      <PersonProfileView profile={profile} lists={lists} self />
    </div>
  );
}
