import { cn } from "@/lib/utils";
import { AvatarPhoto } from "@/features/profile/AvatarPhoto";

import { initials } from "./commentThreads";

/** Quiet tones from the palette, so two people are told apart without a rainbow. */
const TONES = [
  "bg-action text-action-ink",
  "bg-selected text-ink",
  "bg-disabled-surface text-ink-quiet",
  "bg-selected text-ink",
];

function toneFor(name: string): string {
  let hash = 0;
  for (const char of name) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return TONES[hash % TONES.length];
}

/** A decorative photo with initials as a fallback. */
export function CommentAvatar({ name, photoUrl = null, size }: { name: string | null; photoUrl?: string | null; size: "md" | "sm" }) {
  const box = size === "md" ? "h-9 w-9 text-xs" : "h-7 w-7 text-3xs";
  return (
    <AvatarPhoto photoUrl={photoUrl} className={cn("shrink-0 select-none rounded-full object-cover", box)}>
      <span
        aria-hidden="true"
        className={cn(
          "flex shrink-0 select-none items-center justify-center rounded-full font-semibold",
          box,
          name ? toneFor(name) : "bg-selected text-ink-quiet",
        )}
      >
        {initials(name)}
      </span>
    </AvatarPhoto>
  );
}
