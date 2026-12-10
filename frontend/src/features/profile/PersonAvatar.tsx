import { cn } from "@/lib/utils";

import { AvatarPhoto } from "./AvatarPhoto";

interface PersonAvatarProps {
  /** Relative to the API base, or `null` for the initials. Fetched with auth. */
  photoUrl: string | null;
  initials: string;
  /** Spoken for the large photo; the small one beside a name is decoration. */
  alt?:     string;
  size:     "xs" | "sm" | "lg";
}

/**
 * A person's circular photo, or their initials on maroon when they added
 * none or it has not arrived. `lg` is the Profile's mark (80 px on a phone, 112
 * from `sm`); `sm` sits beside a name in a list. Initials are Garamond only at
 * `lg`: a small one is a chip, and Garamond never sets a chip (DESIGN.md, Typeset
 * Title Rule).
 */
export function PersonAvatar({ photoUrl, initials, alt = "", size }: PersonAvatarProps) {
  const box = size === "lg" ? "h-20 w-20 sm:h-28 sm:w-28" : size === "xs" ? "h-8 w-8" : "h-10 w-10";
  return (
    <AvatarPhoto photoUrl={photoUrl} alt={alt} className={cn(box, "shrink-0 rounded-full object-cover ring-1 ring-divider")}>
      <span
        aria-hidden
        className={cn(
          box,
          "grid shrink-0 place-items-center rounded-full bg-action font-semibold text-action-ink",
          size === "lg" ? "font-display text-title sm:text-display" : size === "xs" ? "text-2xs" : "text-small",
        )}
      >
        {initials}
      </span>
    </AvatarPhoto>
  );
}
