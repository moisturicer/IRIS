import { passwordStrength } from "@/lib/passwordPolicy";

/**
 * How hard the password looks to guess (IR-819, ASVS 2.1.8). The segments are decoration; the label, a
 * polite live region, carries the meaning. It guides only: the server decides.
 */
export function PasswordStrengthMeter({ password }: { password: string }) {
  if (!password) return null;
  const { score, label } = passwordStrength(password);
  return (
    <div className="mt-2">
      <div className="flex gap-1" aria-hidden>
        {[1, 2, 3, 4].map((segment) => (
          <span
            key={segment}
            className={`h-1 flex-1 rounded-full ${segment <= score ? "bg-ink" : "bg-selected/55"}`}
          />
        ))}
      </div>
      <p className="mt-1 text-small text-ink-quiet" aria-live="polite">
        Password strength: {label}
      </p>
    </div>
  );
}
