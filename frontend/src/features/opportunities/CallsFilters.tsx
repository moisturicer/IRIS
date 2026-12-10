import { useCallback, useEffect, useId, useRef, useState } from "react";

import { useDialogFocus } from "@/hooks/useDialogFocus";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { PILL_PRIMARY, PILL_SECONDARY } from "@/components/ui/pillStyles";
import { SELECTED } from "@/components/ui/highlightRoles";
import { Select } from "@/components/ui/Select";
import { cn } from "@/lib/utils";
import type { OpportunityType } from "@/types/opportunities";

import { OPPORTUNITY_TYPES } from "./opportunityUtils";

/** A choice in the panel: soft maroon when on, as the board's chips were. */
function choiceClass(on: boolean) {
  return cn(
    "inline-flex shrink-0 items-center gap-1.5 min-h-11 lg:min-h-9 px-3 rounded-full border text-small font-medium whitespace-nowrap",
    COLOUR_TRANSITION,
    FOCUS_RING,
    on ? SELECTED : "border-divider bg-surface text-ink-quiet hover:border-field",
  );
}

export interface CallsFilterValue {
  type:  OpportunityType | null;
  area:  string;
  saved: boolean;
}

interface CallsFiltersProps {
  value:      CallsFilterValue;
  onChange:   (next: CallsFilterValue) => void;
  areas:      string[];
  /** What each type would show, given the search, Area and Saved. */
  typeCounts: Map<OpportunityType, number>;
  allCount:   number;
  savedCount: number;
  resultCount: number;
  /** The Filters button's id, for the page tour. */
  id?: string;
}

/**
 * One Filters control for the board (IR-1407): type, Area and Saved in one
 * panel, as Discover's (IR-1190), at the end of the search row; its count
 * says how many are on.
 */
export function CallsFilters({
  value, onChange, areas, typeCounts, allCount, savedCount, resultCount, id,
}: CallsFiltersProps) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const areaId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const close = useCallback(() => setOpen(false), []);
  useDialogFocus(open, panelRef, close, triggerRef.current);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onPointerDown);
    return () => document.removeEventListener("mousedown", onPointerDown);
  }, [open]);

  const type = OPPORTUNITY_TYPES.find((t) => t.id === value.type) ?? null;
  const count = [type, value.area, value.saved].filter(Boolean).length;

  return (
    <div ref={rootRef} className="relative shrink-0">
      <button
        id={id}
        type="button"
        ref={triggerRef}
        onClick={() => setOpen((o) => !o)}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        aria-label={count ? `Filters, ${count} active` : "Filters"}
        className={cn(
          "relative inline-flex h-11 min-w-11 px-3 items-center justify-center gap-2 rounded-control border text-small font-medium",
          COLOUR_TRANSITION,
          FOCUS_RING,
          count > 0 ? SELECTED : "bg-surface border-field text-ink-quiet",
        )}
      >
        <i className="fas fa-sliders text-label" aria-hidden />
        <span>Filters</span>{" "}
        {count > 0 && (
          <span className="min-w-[18px] h-[18px] px-1 rounded-full bg-action text-action-ink text-label font-semibold flex items-center justify-center">
            {count}
          </span>
        )}
      </button>


      {open && (
        <div id={panelId} ref={panelRef} tabIndex={-1} role="dialog" aria-modal="true" aria-label="Filters"
          className="fixed inset-x-4 bottom-4 z-50 flex max-h-[min(80dvh,40rem)] flex-col overflow-x-hidden rounded-card border border-divider/70 bg-surface shadow-card-md focus:outline-none sm:absolute sm:inset-x-auto sm:bottom-auto sm:right-0 sm:top-full sm:mt-2 sm:w-[26rem]">
          <div className="flex items-center justify-between border-b border-divider/50 px-4 py-3">
            <h2 className="text-small font-semibold text-ink">Filters</h2>
            <button type="button" onClick={close} aria-label="Close filters"
              className={cn("flex h-9 w-9 items-center justify-center rounded-control text-ink-quiet hover:bg-selected/60", FOCUS_RING)}>
              <i className="fas fa-xmark text-small" aria-hidden />
            </button>
          </div>
          <div className="flex min-w-0 flex-col gap-5 overflow-y-auto px-4 py-4">
            <fieldset className="min-w-0">
              <legend className="mb-2 text-small font-semibold text-ink">Type</legend>
              <div className="flex flex-wrap gap-2">
                <button type="button" aria-pressed={value.type === null} onClick={() => onChange({ ...value, type: null })}
                  className={choiceClass(value.type === null)}>
                  All <span className="tabular-nums opacity-80">{allCount}</span>
                </button>
                {OPPORTUNITY_TYPES.map((t) => (
                  <button key={t.id} type="button" aria-pressed={value.type === t.id}
                    onClick={() => onChange({ ...value, type: value.type === t.id ? null : t.id })}
                    className={choiceClass(value.type === t.id)}>
                    <i className={cn("fas text-3xs", t.icon)} aria-hidden />
                    {t.label}
                    <span className="tabular-nums opacity-80">{typeCounts.get(t.id) ?? 0}</span>
                  </button>
                ))}
              </div>
            </fieldset>
            {/* The chosen Area in full on hover: one typed by staff can run long (IR-1313). */}
            <Select id={areaId} label="Area" size="sm" value={value.area} title={value.area || "All Areas"}
              onChange={(e) => onChange({ ...value, area: e.target.value })}>
              <option value="">All Areas</option>
              {areas.map((name) => <option key={name} value={name}>{name}</option>)}
            </Select>
            <div>
              <p className="mb-2 text-small font-semibold text-ink">Show</p>
              <button type="button" aria-pressed={value.saved} onClick={() => onChange({ ...value, saved: !value.saved })}
                className={choiceClass(value.saved)}>
                <i className={cn(value.saved ? "fas" : "far", "fa-bookmark text-3xs")} aria-hidden />
                Saved only <span className="tabular-nums opacity-80">{savedCount}</span>
              </button>
            </div>
          </div>
          <div className="flex items-center justify-between gap-3 border-t border-divider/50 px-4 py-3">
            <button type="button" onClick={() => onChange({ type: null, area: "", saved: false })} disabled={count === 0}
              className={cn(PILL_SECONDARY, "disabled:opacity-50 disabled:pointer-events-none")}>
              Clear filters
            </button>
            <button type="button" onClick={close} className={PILL_PRIMARY}>
              Show {resultCount} call{resultCount === 1 ? "" : "s"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
