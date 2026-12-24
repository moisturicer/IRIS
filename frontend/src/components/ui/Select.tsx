import { forwardRef, useId, type ReactNode, type SelectHTMLAttributes } from "react";

import { FieldLabel, type FieldMarker } from "./FieldLabel";

// Same steps as Input's (IR-539), for its reason: no tailwind-merge. "sm" (IR-585) is the library's 36px
// toolbar step, below the 44px target of 12-accessibility.md section 4.
type Size = "sm" | "md" | "lg";

const SIZES: Record<Size, { control: string; chevron: string }> = {
  sm: { control: "min-h-9 pl-2 pr-8 py-1 text-small",  chevron: "pr-2.5" },
  md: { control: "pl-3 pr-10 py-2 text-control",       chevron: "pr-4" },
  lg: { control: "min-h-11 pl-4 pr-10 py-3 text-base", chevron: "pr-4" },
};

// `size` is omitted from the native attributes for Input's reason: HTML's own
// `size` on a select is a visible-row count, not a size step.
type SelectProps = Omit<SelectHTMLAttributes<HTMLSelectElement>, "size" | "required"> & FieldMarker & {
  label?:    string;
  error?:    string;
  hint?:     ReactNode;
  /** Keeps a line under the field so a message never moves what is below it (IR-1303). */
  reserveErrorSpace?: boolean;
  size?:     Size;
  /**
   * Puts the label beside the control instead of above it, for a toolbar
   * (IR-585). The error and hint still sit underneath.
   */
  inline?:   boolean;
  children:  ReactNode;
};

/**
 * A native `<select>` with Input's contract (IR-539), so the keyboard, the phone's picker and
 * `<optgroup>` work as each platform expects.
 */
export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  (
    {
      label,
      error,
      hint,
      size = "md",
      inline = false,
      reserveErrorSpace = false,
      required,
      optional,
      className = "",
      id,
      children,
      "aria-describedby": describedBy,
      "aria-invalid": ariaInvalid,
      ...rest
    },
    ref,
  ) => {
    const fallbackId = useId();
    const selectId = id ?? label?.toLowerCase().replace(/\s+/g, "-") ?? fallbackId;
    const errorId = `${selectId}-error`;
    const hintId  = `${selectId}-hint`;

    const invalid = Boolean(error) || ariaInvalid === true || ariaInvalid === "true";

    // As in Input: the hint is not rendered under an error, so it is not
    // referenced then either.
    const describedByIds = [
      describedBy,
      error ? errorId : null,
      hint && !error ? hintId : null,
    ]
      .filter(Boolean)
      .join(" ");

    const message = (
      <>
        {error && (
          <p id={errorId} className="flex items-start gap-1.5 text-small text-attention">
            <i className="fas fa-circle-exclamation mt-0.5 shrink-0" aria-hidden />
            {error}
          </p>
        )}
        {hint && !error && <p id={hintId} className="text-small text-ink-quiet">{hint}</p>}
      </>
    );

    return (
      <div className="flex flex-col gap-1">
        <div className={inline ? "flex items-center gap-2" : "flex flex-col gap-1"}>
          {label && <FieldLabel htmlFor={selectId} label={label} optional={optional} />}
          {/* Inline, the control keeps the row's width whatever its options are (IR-1313). */}
          <div className={inline ? "relative min-w-0 flex-1" : "relative"}>
            <select
              ref={ref}
              id={selectId}
              aria-invalid={invalid ? true : undefined}
              aria-describedby={describedByIds || undefined}
              aria-required={required || undefined}
              className={`w-full appearance-none border rounded-control bg-surface outline-none transition-colors
                text-ink cursor-pointer
                ${SIZES[size].control}
                ${invalid
                  ? "border-attention focus:border-attention focus:ring-2 focus:ring-focus"
                  : "border-field focus:border-attention focus:ring-1 focus:ring-focus"
                }
                disabled:cursor-not-allowed disabled:bg-disabled-surface disabled:text-ink-quiet
                ${className}`}
              {...rest}
            >
              {children}
            </select>
            {/* `appearance-none` removes the platform arrow, so a decorative one is drawn. */}
            <span
              aria-hidden
              className={`pointer-events-none absolute inset-y-0 right-0 flex items-center ${SIZES[size].chevron} text-xs text-ink-quiet`}
            >
              <i className="fas fa-chevron-down" />
            </span>
          </div>
        </div>
        {/* One `small` line (20px) is the slot's height, so a one-line message
            fills it exactly; a longer one still grows it (IR-1303). */}
        {reserveErrorSpace ? <div className="min-h-5">{message}</div> : message}
      </div>
    );
  }
);

Select.displayName = "Select";
