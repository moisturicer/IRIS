import { useEffect, useId, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useUIStore } from "@/store/ui.store";
import { useAuth } from "@/hooks/useAuth";
import { useRole } from "@/hooks/useRole";
import { pathFor } from "@/lib/access";
import { preloadScreen } from "@/router/lazyScreens";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { AppearanceSelector } from "@/components/ui/AppearanceSelector";
import { Tooltip } from "@/components/ui/Tooltip";
import { PersonAvatar } from "@/features/profile/PersonAvatar";
import { cn } from "@/lib/utils";

/** Start a screen's download on hover or focus, before the click (IR-1248). */
const prefetch = (path: string) => ({
  onMouseEnter: () => void preloadScreen(path),
  onFocus: () => void preloadScreen(path),
});

interface AccountMenuProps {
  /** The desktop rail is collapsed: show the avatar alone, open to the right. */
  collapsed: boolean;
  /** Called after an item is chosen, so the phone drawer can close. */
  onNavigate?: () => void;
}

const ITEM =
  `flex min-h-11 md:min-h-0 touch:min-h-11 w-full items-center gap-3 rounded-control px-3 py-2 text-left text-sm text-ink hover:bg-selected/60 hover:text-ink ${COLOUR_TRANSITION} ${FOCUS_RING}`;

/**
 * The account menu in the sidebar's user block (IR-413): Profile, Settings and Sign out. A disclosure,
 * not an ARIA `menu`, so Tab and Enter behave as elsewhere. Escape returns focus to the trigger.
 */
export function AccountMenu({ collapsed, onNavigate }: AccountMenuProps) {
  const { user, signOut } = useAuth();
  const { roleName } = useRole();
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuId = useId();
  const preference = useUIStore((state) => state.themePreference);
  const setPreference = useUIStore((state) => state.setThemePreference);

  useEffect(() => {
    if (!open) return;
    function onPointerDown(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onPointerDown);
    return () => document.removeEventListener("mousedown", onPointerDown);
  }, [open]);

  const fullName = [user?.first_name, user?.last_name].filter(Boolean).join(" ") || user?.email || "Your account";
  const initials = `${user?.first_name?.[0] ?? ""}${user?.last_name?.[0] ?? ""}`.toUpperCase() || "?";
  const subtitle = roleName ?? user?.email ?? "";

  const choose = () => {
    setOpen(false);
    onNavigate?.();
  };

  const handleSignOut = async () => {
    setOpen(false);
    await signOut();
  };

  return (
    <div
      ref={containerRef}
      className="relative"
      // Escape is handled here, not on the document, so it closes only this
      // menu: stopping it keeps the phone drawer around it open (AppShell
      // listens on the document).
      onKeyDown={(e) => {
        if (e.key !== "Escape" || !open) return;
        e.stopPropagation();
        setOpen(false);
        triggerRef.current?.focus();
      }}
      // Close only when focus moves to another element outside the menu (Tab
      // out). Pressing a part of the menu that takes no focus, such as an
      // appearance tile, sends focus to nowhere (relatedTarget is null); closing
      // then would unmount the tile before the click lands (IR-1419). A click
      // outside is handled by the mousedown listener above.
      onBlur={(e) => {
        if (!open) return;
        const next = e.relatedTarget as Node | null;
        if (next && !e.currentTarget.contains(next)) setOpen(false);
      }}
    >
      <Tooltip label={fullName} disabled={!collapsed || open} className="block">
      <button
        ref={triggerRef}
        type="button"
        aria-expanded={open}
        aria-controls={menuId}
        // No aria-label: the name comes from the text below, so it begins with what a speech-input user sees
        // (WCAG 2.5.3).
        onClick={() => setOpen((o) => !o)}
        className={cn(
          "flex w-full items-center gap-3 rounded-control p-2 text-left hover:bg-selected/60",
          open && "bg-selected/60",
          collapsed && "md:justify-center md:p-1",
          COLOUR_TRANSITION,
        )}
      >
        <PersonAvatar photoUrl={user?.photo_url ?? null} initials={initials} size="xs" />
        <span className={cn("min-w-0 flex-1", collapsed && "md:sr-only")}>
          <span className="block break-words text-xs font-semibold text-ink">{fullName}</span>
          {subtitle && (
            <>
              <span className="sr-only">,</span>{" "}
              <span className="block break-words text-2xs text-ink-quiet">{subtitle}</span>
            </>
          )}
        </span>
        {/* Outside the name-and-role wrapper, which is itself screen-reader-only
            on the collapsed rail: the purpose is announced in both states. */}
        <span className="sr-only">, account menu</span>
        <i
          aria-hidden
          className={cn(
            "fas fa-chevron-up text-3xs text-ink-quiet transition-transform duration-150 motion-reduce:transition-none",
            !open && "rotate-180",
            collapsed && "md:hidden",
          )}
        />
      </button>
      </Tooltip>

      {open && (
        <div
          id={menuId}
          className={cn(
            "absolute max-h-[calc(100dvh-5rem)] overflow-y-auto bottom-full left-0 right-0 z-50 mb-2 rounded-control border border-divider bg-overlay p-1.5 shadow-card-md animate-fade-in motion-reduce:animate-none",
            collapsed && "md:max-h-[calc(100dvh-2rem)] md:bottom-0 md:left-full md:right-auto md:mb-0 md:ml-3 md:w-60",
          )}
        >
          <div className="border-b border-divider px-3 pb-2 pt-1.5">
            <p className="break-words text-xs font-semibold text-ink">{fullName}</p>
            {user?.email && (
              <p className="truncate text-2xs text-ink-quiet" title={user.email}>
                {user.email}
              </p>
            )}
          </div>
          <AppearanceSelector name={menuId} preference={preference} onPreferenceChange={setPreference} />
          <ul role="list" className="pt-1.5">
            <li>
              <Link to={pathFor("profile")} onClick={choose} {...prefetch(pathFor("profile"))} className={ITEM}>
                <i aria-hidden className="fas fa-user w-4 text-center text-ink-quiet" />
                Profile
              </Link>
            </li>
            <li>
              <Link to={pathFor("settings")} onClick={choose} {...prefetch(pathFor("settings"))} className={ITEM}>
                <i aria-hidden className="fas fa-gear w-4 text-center text-ink-quiet" />
                Settings
              </Link>
            </li>
            <li className="mt-1.5 border-t border-divider pt-1.5">
              <button type="button" onClick={handleSignOut} className={ITEM}>
                <i aria-hidden className="fas fa-arrow-right-from-bracket w-4 text-center text-ink-quiet" />
                Sign out
              </button>
            </li>
          </ul>
        </div>
      )}
    </div>
  );
}
