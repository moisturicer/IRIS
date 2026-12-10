/**
 * One document, as one compact row (IR-1203): its name, its latest version,
 * where any request for it stands, and what the viewer may do with it.
 *
 * The Documents tab draws every document filed with a record through this row
 * -- the manuscript, each document slot, an "Other" item a reviewer asked for,
 * a supplementary attachment -- and Publish's Documents step lists a record
 * type's requirements with it (IR-973), so it takes what it shows from its
 * caller and decides nothing itself. A requirement's row carries its
 * Required/Optional label and its Template (ADR-063 decision 6).
 *
 * A document with more than one version keeps the rest one click away: the
 * row's versions toggle shows `versions` beneath it.
 */
import { useId, useState, type ReactNode } from "react";

import { FOCUS_RING } from "@/components/ui/interaction";
import { cn, formatDate } from "@/lib/utils";
import { RequirementLabel } from "@/features/setup/RequirementLabel";

import { CONTROL_SIZE } from "./controls";

/** A version in words, e.g. "v2 · Ana Cruz · Nov 3, 2026", for a row's `latest`. */
export function byline(version: number, by: string | null | undefined, at: string): string {
  return [`v${version}`, by, formatDate(at)].filter(Boolean).join(" · ");
}

export interface DocumentRowProps {
  /** The document's name, which is also the row's accessible name. */
  name: string;
  /** RDCO's label, for one of its requirements; absent for anything else. */
  required?: boolean;
  /** Context-specific wording; the default remains Required / Optional. */
  requirementLabel?: string;
  /** The requirement's Template to download (a `TemplateDownload`), when it has one. */
  template?: ReactNode;
  /** The latest version in words, e.g. "v2 · Ana Cruz · Nov 3, 2026"; null when nothing is uploaded. */
  latest: string | null;
  /** Where a request for it stands, e.g. an `ItemStatusChip`. */
  status?: ReactNode;
  /** A line under the version: who asked, or why the last upload was refused. */
  note?: ReactNode;
  /** The row's controls: Download, Upload, Remove. */
  actions?: ReactNode;
  /** Every version, newest first, behind the row's toggle, and how many there are. */
  versions?: { count: number; list: ReactNode };
  /** Opens the document in the reader by its name (IR-1325), for one with no versions list. */
  onOpenName?: (opener: HTMLElement) => void;
  /**
   * `line` (the Documents tab, IR-1403): one line per document -- a file-type
   * tile, the name and its version line, with status and actions on the
   * right and the Template or note under the name. `stack` (the default,
   * Publish's Documents step) keeps each part on its own line.
   */
  layout?: "stack" | "line";
  /** The file's type for the `line` tile ("pdf", "xlsx"); a dash when nothing is uploaded. */
  fileType?: string | null;
}

/** The `line` layout's file tile: the file's type in small capitals, or a dash. */
function FileTile({ type }: { type: string | null | undefined }) {
  return (
    <span aria-hidden className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-control border border-divider bg-canvas text-2xs font-bold uppercase leading-none text-ink-quiet">
      {type ? type.slice(0, 4) : "—"}
    </span>
  );
}

export function DocumentRow({
  name, required, requirementLabel, template, latest, status, note, actions, versions, onOpenName, layout = "stack", fileType,
}: DocumentRowProps) {
  const ids = useId();
  const [open, setOpen] = useState(false);
  const hasVersions = versions != null && versions.count > 0;
  const countWords = hasVersions ? `${versions.count} version${versions.count === 1 ? "" : "s"}` : "";
  const title = onOpenName ? (
    <button type="button" onClick={(e) => onOpenName(e.currentTarget)} aria-label={`Open ${name}`}
      className={cn("rounded-control text-left text-accent underline-offset-2 hover:underline", FOCUS_RING)}>
      {name}
    </button>
  ) : name;
  const versionsToggle = hasVersions && (
    // The drawn words lead the name (WCAG 2.5.3), the document's name tells rows apart.
    <button type="button" aria-expanded={open} aria-controls={`${ids}-versions`}
      aria-label={`${countWords} of ${name}`} onClick={() => setOpen((o) => !o)}
      className={cn(CONTROL_SIZE, "inline-flex items-center gap-1.5 rounded-control px-2 text-small font-semibold text-ink-quiet hover:text-accent", FOCUS_RING)}>
      <i className={cn("fas text-2xs", open ? "fa-chevron-up" : "fa-chevron-down")} aria-hidden />
      {countWords}
    </button>
  );
  if (layout === "line") {
    return (
      <li>
        <div role="group" aria-labelledby={`${ids}-name`} className="px-4 py-3">
          <div className="flex flex-wrap items-start gap-x-3 gap-y-2">
            <FileTile type={latest ? fileType : null} />
            <div className="min-w-[10rem] flex-1">
              <div className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
                {/* min-w-0: a long unbroken name wraps instead of pushing past the row (IR-1218). */}
                <h3 id={`${ids}-name`} className="min-w-0 max-w-full break-words text-small font-semibold text-ink">{title}</h3>
                {required != null && <RequirementLabel required={required} label={requirementLabel} />}
              </div>
              <p className="text-label text-ink-quiet">{latest ?? "Not uploaded yet"}</p>
              {template && <div className="mt-1 text-label">{template}</div>}
              {note && <div className="mt-0.5 text-label text-ink-quiet">{note}</div>}
            </div>
            {(status || actions || hasVersions) && (
              <div className="ml-auto flex flex-wrap items-center justify-end gap-1">
                {status}
                {actions}
                {versionsToggle}
              </div>
            )}
          </div>
          {hasVersions && open && <div id={`${ids}-versions`} className="mt-2 sm:ml-11">{versions.list}</div>}
        </div>
      </li>
    );
  }
  return (
    <li>
      <div role="group" aria-labelledby={`${ids}-name`} className="space-y-1.5 px-card-compact py-3">
        <div className="flex flex-wrap items-start justify-between gap-x-3 gap-y-1">
          <div className="min-w-0">
            {/* min-w-0: a long unbroken name wraps in its line instead of pushing past the row (IR-1218). */}
            <div className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
              <h3 id={`${ids}-name`} className="min-w-0 max-w-full break-words text-body font-semibold text-ink">
                {onOpenName ? (
                  <button type="button" onClick={(e) => onOpenName(e.currentTarget)} aria-label={`Open ${name}`}
                    className={cn("rounded-control text-left text-accent underline-offset-2 hover:underline", FOCUS_RING)}>
                    {name}
                  </button>
                ) : name}
              </h3>
              {required != null && <RequirementLabel required={required} label={requirementLabel} />}
            </div>
            <p className="text-small text-ink-quiet">{latest ?? "Not uploaded yet"}</p>
          </div>
          {status}
        </div>
        {template}
        {note && <div className="text-small text-ink-quiet">{note}</div>}
        {(actions || hasVersions) && (
          <div className="flex flex-wrap items-start gap-2">
            {actions}
            {hasVersions && (
              // The drawn words lead the name (WCAG 2.5.3), the document's name tells rows apart.
              <button type="button" aria-expanded={open} aria-controls={`${ids}-versions`}
                aria-label={`${countWords} of ${name}`} onClick={() => setOpen((o) => !o)}
                className={cn(CONTROL_SIZE, "inline-flex items-center gap-1.5 rounded-control px-2 text-small font-semibold text-ink-quiet hover:text-accent", FOCUS_RING)}>
                <i className={cn("fas text-2xs", open ? "fa-chevron-up" : "fa-chevron-down")} aria-hidden />
                {countWords}
              </button>
            )}
          </div>
        )}
        {hasVersions && open && <div id={`${ids}-versions`}>{versions.list}</div>}
      </div>
    </li>
  );
}
