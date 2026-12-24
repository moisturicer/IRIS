/**
 * A form control's label, shared by `Input` and `Select`. The app marks the *optional* field, never the
 * required one (IR-585): "(optional)" sits inside the `<label>`, and a required field has `aria-required`.
 */
interface FieldLabelProps {
  htmlFor:   string;
  label:     string;
  optional?: boolean;
  /** Spacing only, e.g. `mb-1` above a control that is not in a flex column. */
  className?: string;
}

export function FieldLabel({ htmlFor, label, optional, className = "" }: FieldLabelProps) {
  return (
    <label htmlFor={htmlFor} className={`block text-sm font-medium text-ink ${className}`}>
      {label}
      {optional && (
        <>
          {" "}
          <span className="text-small font-normal text-ink-quiet">(optional)</span>
        </>
      )}
    </label>
  );
}

/** The union makes `required optional` a type error. */
export type FieldMarker =
  | {
      /**
       * Sets `aria-required` and renders nothing. Not the native `required`:
       * that would make an empty field `:invalid`, and announced invalid,
       * before anyone has typed in it.
       */
      required?: boolean;
      optional?: never;
    }
  | {
      optional?: boolean;
      required?: never;
    };
