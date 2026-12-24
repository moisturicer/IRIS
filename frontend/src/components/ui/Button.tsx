import { forwardRef, useId, type ButtonHTMLAttributes } from "react";
import { Link, type LinkProps } from "react-router-dom";

type Variant = "primary" | "secondary" | "danger" | "ghost" | "outline";
// "full" (entry screens) and "page" (dialog footers, action rows) live on the primitive because clsx has
// no tailwind-merge: a caller's `py-3.5` would keep both, and stylesheet order would decide. "icon" is
// a square label-less button.
type Size    = "sm" | "md" | "lg" | "page" | "full" | "icon";

interface BaseButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  loading?: boolean;
  /**
   * Said beside a disabled, not-busy button and read as its description (IR-1088). It follows as a sibling
   * on its own line, so use it in a block or wrapping row.
   */
  disabledReason?: string;
}

// An icon button has no text, so its accessible name is required by the type.
type ButtonProps =
  | (BaseButtonProps & { size: "icon"; "aria-label": string })
  | (BaseButtonProps & { size?: Exclude<Size, "icon"> });

const VARIANT_CLASSES: Record<Variant, string> = {
  primary:   "bg-action text-action-ink hover:bg-action-hover active:bg-action-press",
  secondary: "bg-disabled-surface text-ink hover:bg-selected",
  // Maroon like primary (the palette has no red): the glyph and the verb tell them apart, never colour.
  danger:    "bg-action text-action-ink hover:bg-action-hover active:bg-action-press",
  // `aria-pressed:` for a toggle: the attribute selector wins whatever the stylesheet order.
  ghost:     "text-ink-quiet hover:bg-disabled-surface aria-pressed:bg-surface aria-pressed:text-ink aria-pressed:ring-2 aria-pressed:ring-ink",
  outline:   "border border-divider text-ink hover:bg-disabled-surface disabled:border-divider",
};

/**
 * One disabled look for every variant (IR-1088): 3.8:1, where opacity fading left maroon at about 2:1.
 * Tailwind emits `disabled:` after `hover:`, so hover never revives it.
 */
const DISABLED_CLASSES =
  "disabled:cursor-not-allowed disabled:bg-selected disabled:text-ink-quiet disabled:shadow-none";

// Radius and weight ride on the size, not the base: without tailwind-merge, two classes for one property
// leave stylesheet order to decide.
const SIZE_CLASSES: Record<Size, string> = {
  // The first three steps keep arbitrary font sizes: `text-sm` carries a line-height that would resize them.
  // `touch:` is `(pointer: coarse)` (IR-1092).
  sm:   "rounded-full font-medium px-3 py-1.5 text-small touch:min-h-11",
  md:   "rounded-full font-medium px-4 py-2 text-control touch:min-h-11",
  lg:   "rounded-full font-medium px-5 py-2.5 text-control touch:min-h-11",
  page: "rounded-full font-semibold justify-center min-h-11 px-5 text-control",
  // 44px, the height of the entry fields above it (IR-1265); it was 52px.
  full: "rounded-full font-medium w-full justify-center min-h-11 px-5 py-2.5 text-control",
  // 44px on touch-sized screens, 36px beside a pointer (IR-569). Keeps the control radius (DESIGN.md).
  icon: "rounded-control font-medium w-11 h-11 lg:w-9 lg:h-9 touch:w-11 touch:h-11 justify-center text-xs",
};

function buttonClasses(variant: Variant, size: Size, className: string): string {
  return `inline-flex items-center gap-2 transition-colors cursor-pointer
          ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${DISABLED_CLASSES} ${className}`;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = "primary", size = "md", loading, children, className = "", disabled, disabledReason, "aria-describedby": describedBy, ...rest }, ref) => {
    const reasonId = useId();
    const showReason = Boolean(disabled && !loading && disabledReason);
    const button = (
      <button
        ref={ref}
        disabled={disabled || loading}
        aria-describedby={[describedBy, showReason && reasonId].filter(Boolean).join(" ") || undefined}
        className={buttonClasses(variant, size, className)}
        {...rest}
      >
        {loading && (
          <svg className="animate-spin h-4 w-4 shrink-0" fill="none" viewBox="0 0 24 24" aria-hidden focusable={false}>
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
          </svg>
        )}
        {variant === "danger" && !loading && (
          <i className="fas fa-triangle-exclamation shrink-0" aria-hidden />
        )}
        {children}
      </button>
    );
    if (!showReason) return button;
    // A sibling, not a wrapper: the button stays a direct child of its row, so
    // a row that wraps at 360px still wraps. `basis-full` puts the line under
    // the whole row of actions; use the button in a block or wrapping row.
    return (
      <>
        {button}
        <span id={reasonId} className="block w-full basis-full text-small text-ink-quiet">{disabledReason}</span>
      </>
    );
  }
);

Button.displayName = "Button";

interface ButtonLinkProps extends LinkProps {
  variant?: Variant;
  size?: Exclude<Size, "icon">;
}

/**
 * A navigating action is a link to assistive technology but looks like a button (IR-538). No `loading`,
 * `disabled` or `icon` size.
 */
export const ButtonLink = forwardRef<HTMLAnchorElement, ButtonLinkProps>(
  ({ variant = "primary", size = "md", className = "", children, ...rest }, ref) => (
    <Link ref={ref} className={buttonClasses(variant, size, className)} {...rest}>
      {variant === "danger" && <i className="fas fa-triangle-exclamation shrink-0" aria-hidden />}
      {children}
    </Link>
  ),
);

ButtonLink.displayName = "ButtonLink";
