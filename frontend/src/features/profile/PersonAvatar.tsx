import { cn } from "@/lib/utils";

import { AvatarPhoto } from "./AvatarPhoto";

interface PersonAvatarProps {
  photoUrl: string | null;
  initials: string;
  /** The small one beside a name is decoration. */
  alt?:     string;
  size:     "xs" | "sm" | "lg";
}

/** A photo, or initials on maroon. Initials are Garamond only at `lg` (DESIGN.md, Typeset Title Rule). */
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
