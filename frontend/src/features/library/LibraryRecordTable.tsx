import { Link } from "react-router-dom";
import { formatDistanceToNow, parseISO, isValid } from "date-fns";
import type { RecordListItem } from "@/types/records";
import {
  BADGE_TONE_CLASS,
  formatAuthorList,
  highlightMatch,
  metaBadges,
  recordYearLabel,
} from "@/features/discover/discoverUtils";
import { cn } from "@/lib/utils";
import { PIPELINE_STATUS } from "@/lib/constants";
import type { ReadingStatus } from "@/api/library";
import { READING_STATUSES, readingStatusLabel } from "@/store/library.store";

export type LibraryLayout = "list" | "grid";

interface LibraryRecordTableProps {
  records: RecordListItem[];
  layout: LibraryLayout;
  query: string;
  selected: Set<number>;
  onToggleSelect: (id: number) => void;
  onToggleAll: () => void;
  onCite: (record: RecordListItem) => void;
  /** Omitted where a paper cannot be taken out of the view (history). */
  onRemove?: (id: number) => void;
  /** What removing does here: "Remove from library" or "Remove from folder". */
  removeLabel?: string;
  /** ISO timestamps, only supplied by the reading-history view. */
  viewedAt?: Record<number, string>;
  /** The account's Reading status per saved paper (IR-566), shown on a grid card. */
  readingStatusOf?: Record<number, ReadingStatus | null>;
}

/**
 * Only the three provenance badges belong in a STATUS / IP column — the topic
 * and record-type badges are already carried by the title row on Discover, and
 * repeating them here would crowd out the one thing this column is for.
 */
function statusBadges(record: RecordListItem) {
  return metaBadges(record).filter(
    (b) => b.tone === "ip" || b.tone === "commercial" || b.tone === "extension",
  );
}

function viewedLabel(iso: string | undefined): string | null {
  if (!iso) return null;
  const parsed = parseISO(iso);
  if (!isValid(parsed)) return null;
  return `Viewed ${formatDistanceToNow(parsed, { addSuffix: true })}`;
}

const ROW_GRID = "md:grid-cols-[1.5rem_minmax(0,1fr)_11rem_5rem_10rem_4.5rem]";

export function LibraryRecordTable({
  records,
  layout,
  query,
  selected,
  onToggleSelect,
  onToggleAll,
  onCite,
  onRemove,
  removeLabel = "Remove from library",
  viewedAt,
  readingStatusOf,
}: LibraryRecordTableProps) {
  const allSelected = records.length > 0 && records.every((r) => selected.has(r.id));

  const actions = (record: RecordListItem) => (
    <div className="flex items-center gap-0.5">
      {/* Only a published paper is cited (IR-1305). A list item carries no
          `capabilities`, so this mirrors the server's `cite` rule, which
          Paper View reads. */}
      {record.pipeline_status === PIPELINE_STATUS.PUBLISHED && (
        <button
          type="button"
          onClick={() => onCite(record)}
          aria-label={`Cite ${record.title}`}
          title="Cite"
          className="p-1.5 rounded-control text-ink-quiet hover:text-accent hover:bg-selected/60 transition-colors"
        >
          <i className="fas fa-quote-right text-label" aria-hidden />
        </button>
      )}
      {onRemove && (
        <button
          type="button"
          onClick={() => onRemove(record.id)}
          aria-label={`${removeLabel}: ${record.title}`}
          title={removeLabel}
          className="p-1.5 rounded-control text-ink-quiet hover:text-accent hover:bg-selected/60 transition-colors"
        >
          <i className="fas fa-bookmark text-label" aria-hidden />
        </button>
      )}
    </div>
  );

  const badges = (record: RecordListItem, dash = true) => {
    const list = statusBadges(record);
    if (list.length === 0) {
      return dash ? <span className="text-small text-ink-quiet">—</span> : null;
    }
    return (
      <div className="flex flex-wrap gap-1">
        {list.map((badge) => (
          <span
            key={badge.label}
            className={cn(
              "px-1.5 py-0.5 rounded-control text-label font-semibold whitespace-nowrap",
              BADGE_TONE_CLASS[badge.tone],
            )}
          >
            {badge.label}
          </span>
        ))}
      </div>
    );
  };

  if (layout === "grid") {
    return (
      <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {records.map((record) => {
          const status = readingStatusOf?.[record.id];
          const viewed = viewedLabel(viewedAt?.[record.id]);
          return (
            <li
              key={record.id}
              className={cn(
                "group relative flex flex-col rounded-card border bg-surface p-card-compact transition-[border-color,box-shadow] duration-200 hover:shadow-card-md md:p-card",
                selected.has(record.id) ? "border-ink" : "border-divider/70",
              )}
            >
              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={selected.has(record.id)}
                  onChange={() => onToggleSelect(record.id)}
                  aria-label={`Select ${record.title}`}
                  className="relative z-10 h-4 w-4 accent-accent"
                />
                <p className="min-w-0 flex-1 break-words text-label text-ink-quiet">
                  {[record.record_type_name, recordYearLabel(record)].filter((part) => part && part !== "—").join(" · ")}
                </p>
                <div className="relative z-10 -mr-1.5">{actions(record)}</div>
              </div>
              <h3 className="mt-2 font-display text-title font-semibold leading-snug text-ink">
                <Link
                  to={`/records/${record.id}`}
                  className="break-words rounded-control transition-colors group-hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-focus focus-visible:ring-offset-2 after:absolute after:inset-0 after:rounded-card after:content-['']"
                >
                  {highlightMatch(record.title, query)}
                </Link>
              </h3>
              <p className="mt-1 break-words text-small text-ink-quiet">
                <span className={formatAuthorList(record.authors, 2) === "Authors not recorded" ? "italic" : undefined}>{formatAuthorList(record.authors, 2)}</span>
              </p>
              {viewed && <p className="mt-0.5 text-label text-ink-quiet">{viewed}</p>}
              <div className="mt-auto flex flex-wrap items-center gap-1.5 pt-4">
                {status && (
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-surface px-2.5 py-0.5 text-2xs font-semibold text-accent ring-1 ring-field">
                    <i className={cn("fas", READING_STATUSES.find((s) => s.value === status)?.icon)} aria-hidden />
                    {readingStatusLabel(status)}
                  </span>
                )}
                {badges(record, false)}
              </div>
            </li>
          );
        })}
      </ul>
    );
  }

  return (
    <div className="bg-surface border border-divider/70 rounded-card overflow-hidden">
      {/* Column headings only make sense once the row is actually columnar. */}
      <div
        className={cn(
          "hidden md:grid gap-3 items-center px-4 py-2.5 bg-canvas border-b border-divider/70",
          ROW_GRID,
        )}
      >
        <input
          type="checkbox"
          checked={allSelected}
          onChange={onToggleAll}
          aria-label="Select all records"
          className="accent-accent"
        />
        <span className="text-label font-bold text-ink-quiet">Title</span>
        <span className="text-label font-bold text-ink-quiet">Authors</span>
        <span className="text-label font-bold text-ink-quiet">Published</span>
        <span className="text-label font-bold text-ink-quiet">Status / IP</span>
        <span className="text-label font-bold text-ink-quiet text-right">
          Actions
        </span>
      </div>

      <ul className="divide-y divide-divider/50">
        {records.map((record) => (
          <li
            key={record.id}
            className={cn(
              "grid gap-x-3 gap-y-1.5 items-start md:items-center px-4 py-3 transition-colors",
              ROW_GRID,
              selected.has(record.id) ? "bg-disabled-surface" : "hover:bg-selected/20",
            )}
          >
            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={selected.has(record.id)}
                onChange={() => onToggleSelect(record.id)}
                aria-label={`Select ${record.title}`}
                className="accent-accent"
              />
            </div>

            <div className="min-w-0 flex items-center gap-2">
              <div className="min-w-0">
                <Link
                  to={`/records/${record.id}`}
                  // Whole, however long: recognising the paper is the point of
                  // the row (the Full Text Rule, IR-1219).
                  className="block break-words text-body font-semibold text-ink hover:text-accent leading-snug"
                >
                  {highlightMatch(record.title, query)}
                </Link>
                {viewedLabel(viewedAt?.[record.id]) && (
                  <p className="text-label text-ink-quiet mt-0.5">
                    {viewedLabel(viewedAt?.[record.id])}
                  </p>
                )}
              </div>
            </div>

            <p className="break-words text-small text-ink-quiet">
              <span className="md:hidden text-ink-quiet">By </span>
              <span className={formatAuthorList(record.authors, 2) === "Authors not recorded" ? "italic text-ink-quiet" : undefined}>{formatAuthorList(record.authors, 2)}</span>
            </p>

            <p className="text-small text-ink-quiet tabular-nums">{recordYearLabel(record)}</p>

            {badges(record)}

            <div className="md:justify-self-end">{actions(record)}</div>
          </li>
        ))}
      </ul>
    </div>
  );
}
