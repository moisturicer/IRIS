import { useEffect, useId, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useUIStore } from "@/store/ui.store";
import { useAuth } from "@/hooks/useAuth";
import { useRole } from "@/hooks/useRole";
import { pathFor } from "@/lib/access";
import { preloadScreen } from "@/router/lazyScreens";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { Tooltip } from "@/components/ui/Tooltip";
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

const appearances = [
  { value: "light", label: "Light" },
  { value: "dark", label: "Dark" },
  { value: "system", label: "System" },
] as const;

const ITEM =
  `flex min-h-11 md:min-h-0 touch:min-h-11 w-full items-center gap-3 rounded-control px-3 py-2 text-left text-sm text-ink hover:bg-selected/60 hover:text-ink ${COLOUR_TRANSITION} ${FOCUS_RING}`;

/**
 * The account menu in the sidebar's user block (IR-413, spec §4.2).
 *
 * Profile, Settings and Sign out live here rather than in the nav
 * list: they are about the person, not places in the research. Help left for
 * the sidebar's footer in IR-1085, where every role finds it without opening
 * a menu. A disclosure
 * (a button that shows and hides a list of links), not an ARIA `menu` --
 * every item is a plain link or button, so Tab and Enter behave exactly as
 * they do everywhere else on the page.
 *
 * Escape closes it and returns focus to the trigger; so does a click outside
 * or Tab leaving it. It opens upward above the user block, or to the right
 * of the collapsed rail.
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
      onBlur={(e) => {
        if (!open) return;
        const container = e.currentTarget;
        window.setTimeout(() => {
          if (!container.contains(document.activeElement)) setOpen(false);
        }, 0);
      }}
    >
      {/* The rail's tooltip (IR-1086), on hover and focus; not while the menu is
          open, which opens to the same side. */}
      <Tooltip label={fullName} disabled={!collapsed || open} className="block">
      <button
        ref={triggerRef}
        type="button"
        aria-expanded={open}
        aria-controls={menuId}
        // No aria-label: the name is computed from the text below -- the
        // visible name and role, in order, then a hidden "account menu" -- so
        // it always begins with what a speech-input user sees (WCAG 2.5.3).
        onClick={() => setOpen((o) => !o)}
        className={cn(
          "flex w-full items-center gap-3 rounded-control p-2 text-left hover:bg-selected/60",
          open && "bg-selected/60",
          collapsed && "md:justify-center md:p-1",
          COLOUR_TRANSITION,
        )}
      >
        <span
          aria-hidden
          className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-action text-2xs font-semibold text-action-ink"
        >
          {initials}
        </span>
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
          <fieldset className="mx-2 mt-2 border-b border-divider pb-2">
            <legend className="text-xs font-semibold text-ink">Appearance</legend>
            <div className="flex">
              {appearances.map(({ value, label }) => (
                <label
                  key={value}
                  onClick={(event) => {
                    // The empty space around a native radio does not always
                    // activate its label consistently across browsers. Keep
                    // the whole option surface actionable as well.
                    if (event.target !== event.currentTarget) return;
                    event.preventDefault();
                    setPreference(value);
                    event.currentTarget.querySelector<HTMLInputElement>("input[type='radio']")?.focus();
                  }}
                  className="flex min-h-11 min-w-11 flex-1 cursor-pointer items-center justify-center gap-1 rounded-control px-1 text-xs text-ink hover:bg-selected/60"
                >
                  <input
                    type="radio"
                    name={menuId}
                    value={value}
                    checked={preference === value}
                    onChange={() => setPreference(value)}
                    className="h-5 w-5 shrink-0 cursor-pointer accent-accent"
                  />
                  <span>{label}</span>
                </label>
              ))}
            </div>
          </fieldset>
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
