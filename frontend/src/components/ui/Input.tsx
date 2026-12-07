import { forwardRef, useId, type InputHTMLAttributes, type ReactNode } from "react";

import { FieldLabel, type FieldMarker } from "./FieldLabel";

// "lg" is the entry-screen step: a 44px-tall control, per 12-accessibility.md
// section 4, which adopts 2.5.5 because the product is used on phones. Like
// Button's sizes it lives on the primitive, because clsx has no tailwind-merge
// and a caller's `py-3` would not replace the primitive's `py-2` -- both
// survive and stylesheet order decides.
type Size = "md" | "lg";

const SIZE_CLASSES: Record<Size, string> = {
  md: "px-3 py-2 text-control",
  // 44px and the app's 14px control text from `sm` up (IR-1265); 16px on a
  // phone, where iOS Safari zooms into any field set smaller.
  lg: "min-h-11 px-3.5 py-2 text-base sm:text-control",
};

// `size` is omitted from the native attributes deliberately: HTML's own `size`
// is a character-count number, and letting it through would make `size="lg"`
// silently mean two different things.
type InputProps = Omit<InputHTMLAttributes<HTMLInputElement>, "size" | "required"> & FieldMarker & {
  label?:   string;
  error?:   string;
  /** Text, or text with a decorative glyph -- "At least 12 characters" with a check. */
  hint?:    ReactNode;
  /**
   * Keeps a one-line slot under the field for its hint or error, even when
   * there is neither, so a message appearing never moves what is below it
   * (IR-1303). Off by default: most forms let the message take its own room.
   */
  reserveErrorSpace?: boolean;
  size?:    Size;
  leading?: React.ReactNode;
  /**
   * Interactive affordance pinned inside the field's trailing edge -- a
   * show/hide password toggle, say. Unlike `leading`, which is decorative and
   * click-through, this stays clickable, so whatever is passed must carry its
   * own accessible name.
   */
  trailing?: React.ReactNode;
};

export const Input = forwardRef<HTMLInputElement, InputProps>(
  (
    {
      label,
      error,
      hint,
      size = "md",
      leading,
      trailing,
      reserveErrorSpace = false,
      required,
      optional,
      className = "",
      id,
      "aria-describedby": describedBy,
      "aria-invalid": ariaInvalid,
      ...rest
    },
    ref,
  ) => {
    // Only used when the caller gave neither an id nor a label to derive one
    // from; a generated id is still better than none, because without it the
    // <label> and the error text have nothing to point at.
    const fallbackId = useId();
    const inputId = id ?? label?.toLowerCase().replace(/\s+/g, "-") ?? fallbackId;
    const errorId = `${inputId}-error`;
    const hintId  = `${inputId}-hint`;

    // A field can be invalid without owning the sentence that explains why:
    // a rejected sign-in is described by one alert above the form, not by a
    // message under each field. Callers say so with a bare `aria-invalid`, and
    // the field must then look and announce invalid just the same.
    const invalid = Boolean(error) || ariaInvalid === true || ariaInvalid === "true";

    // The hint is not rendered while an error is showing, so it must not be
    // referenced then either -- aria-describedby pointing at a missing node is
    // announced as nothing at all in some screen readers.
    const describedByIds = [
      describedBy,
      error ? errorId : null,
      hint && !error ? hintId : null,
    ]
      .filter(Boolean)
      .join(" ");

    // Maroon (12.3:1 on white) with a glyph, so the error is readable and is
    // not carried by colour alone (IR-359). The glyph is aria-hidden, so the
    // description the field announces is the sentence only.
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
        {label && <FieldLabel htmlFor={inputId} label={label} optional={optional} />}
        <div className="relative">
          {leading && (
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-ink-quiet">
              {leading}
            </div>
          )}
          <input
            ref={ref}
            id={inputId}
            aria-invalid={invalid ? true : undefined}
            aria-describedby={describedByIds || undefined}
            aria-required={required || undefined}
            className={`w-full border rounded-control outline-none transition-colors
              placeholder:text-ink-quiet text-ink
              ${SIZE_CLASSES[size]}
              ${leading ? "pl-9" : ""}
              ${trailing ? "pr-16" : ""}
              ${invalid
                // Maroon is also the focus colour (IR-359), so an invalid field
                // keeps a maroon border at rest and takes a heavier ring on
                // focus; the glyph on its message says the rest.
                ? "border-attention focus:border-attention focus:ring-2 focus:ring-focus"
                : "border-field focus:border-attention focus:ring-1 focus:ring-focus"
              }
              disabled:bg-disabled-surface disabled:text-disabled-ink
              ${className}`}
            {...rest}
          />
          {trailing && (
            <div className="absolute inset-y-0 right-0 pr-3 flex items-center">
              {trailing}
            </div>
          )}
        </div>
        {/* One `small` line (20px) is the slot's height, so a one-line message
            fills it exactly; a longer one still grows it (IR-1303). */}
        {reserveErrorSpace ? <div className="min-h-5">{message}</div> : message}
      </div>
    );
  }
);

Input.displayName = "Input";
