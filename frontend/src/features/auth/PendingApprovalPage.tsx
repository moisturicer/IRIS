/**
 * Shown to a signed-in user with no role yet, in place of the app shell (IR-537). `role_request` tells
 * pending from declined. It promises no turnaround: nothing on the server backs one.
 */
import { useId } from "react";
import { useAuth } from "@/hooks/useAuth";
import { EntryFrame, EntryTab } from "@/components/auth/EntryFrame";
import { Button } from "@/components/ui/Button";
import type { OwnRoleRequest } from "@/types/auth";

function withArticle(role: string): string {
  return `${/^[aeiou]/i.test(role) ? "an" : "a"} ${role}`;
}

interface Standing {
  title: string;
  message: string;
}

function standingOf(request: OwnRoleRequest | null | undefined, email: string): Standing {
  if (request?.status === "pending") {
    return {
      title: "Waiting for approval",
      message: `An administrator is reviewing your request to join as ${withArticle(request.requested_role)}. You'll get an email at ${email} when they decide.`,
    };
  }
  if (request?.status === "declined") {
    return {
      title: "Request not approved",
      message: `Your request to join as ${withArticle(request.requested_role)} was not approved. Contact an administrator if you think this is a mistake.`,
    };
  }
  // Neither "reviewing" nor "declined" would be true with no request.
  return {
    title: "No role assigned",
    message: "Your account doesn't have a role yet, so there is nothing for IRIS to open. Contact an administrator to have one assigned.",
  };
}

export function PendingApprovalPage() {
  const { user, signOut } = useAuth();
  const registeredId = useId();

  const handleLogout = () => signOut();

  if (!user) return null;

  const request = user.role_request;
  const { title, message } = standingOf(request, user.email);

  return (
    <EntryFrame tabs={<EntryTab>Account status</EntryTab>}>
      <h2 className="text-balance font-display text-display font-semibold text-ink">{title}</h2>
      <p className="mt-3 text-pretty text-body text-ink-quiet">{message}</p>

      <div
        role="group"
        aria-labelledby={registeredId}
        className="mt-section-lg border border-divider bg-surface px-5 py-4"
      >
        <p id={registeredId} className="text-label font-semibold text-ink-quiet">
          Registered as
        </p>
        <dl className="mt-3 grid grid-cols-1 gap-x-4 gap-y-2 text-small sm:grid-cols-3">
          <dt className="text-ink-quiet">Name</dt>
          <dd className="font-semibold text-ink sm:col-span-2">
            {user.first_name} {user.last_name}
          </dd>
          <dt className="mt-1 text-ink-quiet sm:mt-0">Email</dt>
          <dd className="break-all text-ink sm:col-span-2">{user.email}</dd>
          {request && (
            <>
              <dt className="mt-1 text-ink-quiet sm:mt-0">Requested role</dt>
              <dd className="text-ink sm:col-span-2">{request.requested_role}</dd>
            </>
          )}
        </dl>
      </div>

      <div className="mt-section-lg">
        <Button type="button" variant="outline" size="full" onClick={handleLogout}>
          Sign out
        </Button>
        {request?.status === "pending" && (
          <p className="mt-3 text-center text-small text-ink-quiet">
            Signing out doesn&apos;t withdraw your request.
          </p>
        )}
      </div>
    </EntryFrame>
  );
}
