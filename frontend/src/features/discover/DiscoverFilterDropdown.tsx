import { useEffect, useId, useRef, useState } from "react";

import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import { SELECTED } from "@/components/ui/highlightRoles";

/**
 * An option always carries the stable value the API expects (`value`) plus the
 * label a human reads. Options are supplied by the caller — the page builds
 * them from reference-data endpoints, so nothing here is hard-coded.
 */
export interface FilterOption {
  value: string;
  label: string;
}

interface BaseProps {
  /**
   * What the control filters, e.g. "Type". It is drawn above the button as a
   * visible label (IR-1082), and the button's accessible name is that label
   * followed by what is chosen ("Type Project"), so the visible words and the
   * name agree and the name always starts with the label.
   */
  name: string;
  options: FilterOption[];
  /** Shown in place of the list while reference data is still loading. */
  loading?: boolean;
  /** Shown when the endpoint returned nothing. */
  emptyHint?: string;
  /**
   * The list opens in the flow under the button rather than floating over the
   * page. For the filter sheet, whose scrolling body would clip a popover.
   */
  inline?: boolean;
  /** Stretch to the container's width, for the stacked sheet layout. */
  block?: boolean;
}

interface SingleProps extends BaseProps {
  multi?: false;
  selected: string;
  onChange: (value: string) => void;
}

interface MultiProps extends BaseProps {
  multi: true;
  selected: string[];
  onChange: (value: string[]) => void;
}

type DiscoverFilterDropdownProps = SingleProps | MultiProps;

/** Single-select uses this sentinel for "no filter applied". */
export const ALL_VALUE = "all";

export function DiscoverFilterDropdown(props: DiscoverFilterDropdownProps) {
  const { name, options, loading = false, emptyHint, inline = false, block = false } = props;
  const [open, setOpen] = useState(false);
  const listId = useId();
  const labelId = useId();
  const buttonId = useId();
  const valueId = useId();
  const triggerRef = useRef<HTMLButtonElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;

    function handlePointerDown(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    function handleKeyDown(e: KeyboardEvent) {
      // Close this list only. In the filter sheet the same Escape would also
      // close the dialog; catching it first keeps one key press to one closing.
      if (e.key === "Escape") {
        e.stopPropagation();
        setOpen(false);
        triggerRef.current?.focus();
      }
    }

    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown, true);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown, true);
    };
  }, [open]);

  const isActive = props.multi ? props.selected.length > 0 : props.selected !== ALL_VALUE && props.selected !== "";

  /** What the button shows under its label: the choice, or "Any" when nothing narrows. */
  const valueText = props.multi
    ? props.selected.length === 0
      ? "Any"
      : props.selected.length === 1
        ? options.find((o) => o.value === props.selected[0])?.label ?? "1 selected"
        : `${props.selected.length} selected`
    : options.find((o) => o.value === props.selected)?.label ?? "Any";

  return (
    <div className={cn("relative", block && "w-full")} ref={containerRef}>
      <label id={labelId} htmlFor={buttonId} className="mb-1 block text-small font-medium text-ink-quiet">{name}</label>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        ref={triggerRef}
        id={buttonId}
        aria-labelledby={`${labelId} ${valueId}`}
        aria-controls={open ? listId : undefined}
        aria-expanded={open}
        aria-haspopup="listbox"
        className={cn(
          "inline-flex min-h-11 items-center gap-1.5 px-3.5 py-2 rounded-control border text-small font-medium",
          COLOUR_TRANSITION,
          FOCUS_RING,
          block ? "w-full justify-between" : "max-w-[18rem]",
          isActive
            ? SELECTED
            : "bg-surface text-ink-quiet border-field hover:border-field",
        )}
      >
        <span id={valueId} className="min-w-0 break-words text-left">{valueText}</span>
        <i
          className={cn(
            "fas fa-chevron-down text-label text-ink-quiet shrink-0 transition-transform motion-reduce:transition-none",
            open && "rotate-180",
          )}
          aria-hidden
        />
      </button>

      {open && (
        <div
          id={listId}
          role="listbox"
          // A listbox needs its own accessible name (axe: aria-input-field-name).
          aria-label={name}
          aria-multiselectable={props.multi || undefined}
          className={cn(
            "max-h-64 overflow-y-auto bg-surface rounded-card border border-divider/70 py-1.5",
            inline ? "mt-2 w-full" : "absolute left-0 top-full mt-2 w-64 shadow-card-md z-50",
          )}
        >
          {loading ? (
            <p className="px-3 py-2 text-small text-ink-quiet">Loading…</p>
          ) : options.length === 0 ? (
            <p className="px-3 py-2 text-small text-ink-quiet">{emptyHint ?? "No options available."}</p>
          ) : (
            options.map((option) => {
              const selected = props.multi
                ? props.selected.includes(option.value)
                : props.selected === option.value;

              return (
                <button
                  key={option.value}
                  type="button"
                  role="option"
                  aria-selected={selected}
                  onClick={() => {
                    if (props.multi) {
                      props.onChange(
                        selected
                          ? props.selected.filter((v) => v !== option.value)
                          : [...props.selected, option.value],
                      );
                    } else {
                      props.onChange(option.value);
                      setOpen(false);
                      triggerRef.current?.focus();
                    }
                  }}
                  className={cn(
                    "min-h-11 [@media(pointer:fine)]:min-h-9 w-full flex items-center justify-between gap-2 px-3 py-2 text-small text-ink text-left hover:bg-selected/20",
                    COLOUR_TRANSITION,
                    FOCUS_RING,
                  )}
                >
                  <span className="min-w-0 break-words">{option.label}</span>
                  {selected && <i className="fas fa-check text-accent text-label shrink-0" aria-hidden />}
                </button>
              );
            })
          )}

          {props.multi && props.selected.length > 0 && (
            <div className="border-t border-divider/50 mt-1 pt-1">
              <button
                type="button"
                onClick={() => props.onChange([])}
                className={cn(
                  "min-h-11 [@media(pointer:fine)]:min-h-9 w-full px-3 py-2 text-left text-small font-medium text-ink-quiet hover:text-accent",
                  COLOUR_TRANSITION,
                  FOCUS_RING,
                )}
              >
                Clear selection
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
