import { useCallback, useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { reviewsApi, seatsApi } from "@/api/reviews";
import { PageHeader } from "@/components/layout/PageHeader";
import { usePageTour } from "@/features/onboarding/usePageTour";
import { EmptyState } from "@/components/shared/EmptyState";
import { InterruptedState } from "@/components/shared/InterruptedState";
import { ClearanceStrip, hasStrip } from "@/components/shared/ClearanceStrip";
import { ResearchCard } from "@/components/shared/ResearchCard";
import { Badge, Button, ButtonLink, Skeleton } from "@/components/ui";
import { LOAD_ERROR } from "@/components/ui/fieldClasses";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { usePageTitle } from "@/hooks/useDocumentTitle";
import { errorDetail } from "@/lib/errorDetail";
import { failureMessage, readFailureKind, type ReadFailureKind } from "@/lib/readFailure";
import { reviewHref } from "@/features/records/capabilities";
import { isCoordinator, pathFor } from "@/lib/access";
import { cn, formatDate } from "@/lib/utils";
import { useAuthStore } from "@/store/auth.store";
import type { MyReviewsPage as Page, MyReviewsRow, MyReviewsTab } from "@/types/reviews";

import { AssignReviewerDialog } from "./AssignReviewerDialog";
import {
  OUTCOME_FILTERS,
  SORTS,
  TABS,
  WAITING_ON_LABEL,
  dueLabel,
  holderLine,
  kickerParts,
  overdueLabel,
  pageLine,
  readView,
  routingLine,
  stripNamesHolder,
  viewSearch,
  waitLabel,
  type MyReviewsView,
} from "./myReviews";
import { myReviewsTourSteps, REVIEWER_TOUR_TARGETS } from "./reviewerTours";
import { SELECTED } from "@/components/ui/highlightRoles";
import { useLiveRefresh } from "@/hooks/useLiveRefresh";

/**
 * My Reviews (IR-268; ADR-032 §9 and its 2026-10-08 Amendment, ui-ux/16 §5).
 *
 * Your own seats plus your office's pool, as the work to do (To review), the
 * work under way (In review) and the decisions made (Done). It replaces the
 * Review Queue's Awaiting me / Cleared / Sent back, whose tabs were outcomes:
 * here outcomes are filters on Done.
 *
 * The page is a locator. Every row opens the record's Paper View at its
 * Review section, where *Open review* records when the review starts. The
 * only acts here are *Claim* and *Assign*, on an office's unclaimed records;
 * after either the page refetches and says where the row went. Nothing polls.
 *
 * What the server says decides everything shown: who may claim or assign is
 * on each row, and a coordinator is known from `review_access`.
 */
export default function MyReviewsPage() {
  const [params, setParams] = useSearchParams();
  const { view, replace } = readView(params);
  const viewer = useAuthStore((s) => s.user);
  const access = viewer?.review_access;
  const coordinatorOffice = isCoordinator(access) ? access?.offices[0] ?? null : null;

  const [page, setPage] = useState<Page | null>(null);
  // The tab carries the work waiting on the reader, so a count is seen without opening it (IR-1073).
  const waiting = page?.counts.to_review;
  usePageTitle(waiting ? `My Reviews (${waiting})` : null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  /** Why `loadError` is set (IR-906): a timeout offers Retry, a refusal offers none. */
  const [loadKind, setLoadKind] = useState<ReadFailureKind>("failed");
  const [loadingMore, setLoadingMore] = useState(false);
  const [rowErrors, setRowErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [assigning, setAssigning] = useState<MyReviewsRow | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const ids = useId();
  const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  // The retired Review Queue's `?status=` is translated once, then replaced.
  useEffect(() => {
    if (replace != null) setParams(replace, { replace: true });
  }, [replace, setParams]);

  const { tab, outcome, office, overdue } = view;
  // Done is always newest first, and the server refuses a sort there.
  const sort = tab === "done" ? null : view.sort;

  /** Reload the tab; whether it worked, so an act announces only what is shown. */
  const load = useCallback(async (): Promise<boolean> => {
    setLoadError(null);
    try {
      const { data } = await reviewsApi.mine({ tab, outcome, office, cursor: null, sort, overdue });
      setPage(data);
      return true;
    } catch (error) {
      // An empty tab and a failed request must not look alike.
      setLoadKind(readFailureKind(error));
      setLoadError(failureMessage(error, { lead: "My Reviews could not be loaded." }));
      return false;
    }
  }, [tab, outcome, office, sort, overdue]);
  // Live updates (ADR-073): a reviews hint, reconnect or focus reloads the tab quietly.
  useLiveRefresh(["reviews"], () => { void load(); });

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setRowErrors({});
    load().finally(() => {
      if (!cancelled) setLoading(false);
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  /** Read the tab again, from the top, at the reader's request. */
  const retry = () => {
    setLoading(true);
    setRowErrors({});
    void load().finally(() => setLoading(false));
  };

  const go = (next: Partial<MyReviewsView>) => {
    const merged: MyReviewsView = { ...view, ...next };
    // A filter belongs to the tab it was set on (IR-1210): a new tab starts
    // without Overdue only, as leaving Done drops its outcome below.
    if (merged.tab !== view.tab) merged.overdue = false;
    // Each tab keeps only its own controls: outcome on Done, sort and overdue elsewhere.
    if (merged.tab === "done") {
      merged.sort = "due";
      merged.overdue = false;
    } else {
      merged.outcome = null;
    }
    setAnnouncement("");
    setParams(viewSearch(merged));
  };

  const showMore = async () => {
    if (!page?.next) return;
    setLoadingMore(true);
    try {
      const { data } = await reviewsApi.mine({ tab, outcome, office, cursor: page.next, sort, overdue });
      setPage({ ...data, rows: [...page.rows, ...data.rows] });
    } catch (error) {
      setLoadError(failureMessage(error, { lead: "More of Done could not be loaded." }));
    } finally {
      setLoadingMore(false);
    }
  };

  const claim = async (row: MyReviewsRow) => {
    if (row.assignment == null) return;
    setBusy(row.key);
    setAnnouncement("");
    setRowErrors((e) => ({ ...e, [row.key]: "" }));
    try {
      await seatsApi.claim(row.assignment);
      if (await load()) setAnnouncement("Claimed. It's in To review as yours.");
    } catch (err) {
      setRowErrors((e) => ({ ...e, [row.key]: errorDetail(err, "The review could not be claimed.") }));
    } finally {
      setBusy(null);
    }
  };

  const assigned = async (name: string, self: boolean) => {
    setAssigning(null);
    if (!(await load())) return;
    setAnnouncement(self ? "Assigned to you. It's in To review as yours." : `Assigned to ${name}. It's in their To review.`);
  };

  const onTabKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (step === 0) return;
    e.preventDefault();
    const at = TABS.findIndex((t) => t.key === tab);
    const next = TABS[(at + step + TABS.length) % TABS.length].key;
    go({ tab: next });
    tabRefs.current[next]?.focus();
  };

  const officeLabel = coordinatorOffice?.toUpperCase() ?? "";
  const rows = page?.rows ?? [];
  /** The tab has something listed, so a sort or an overdue filter has something to act on. */
  const listed = rows.length > 0;
  // The guided tour (IR-1393): once per account, for a reader with review work.
  const tour = usePageTour("reviews", {
    ready: !loading,
    steps: myReviewsTourSteps({
      office: access?.offices[0]?.toUpperCase() ?? null,
      coordinator: coordinatorOffice != null,
      listed,
      filters: tab === "done" || listed || overdue,
    }),
  });

  return (
    <div>
      <PageHeader
        title="My Reviews"
        description={pageLine(access?.offices[0])}
        actions={
          <>
            {coordinatorOffice && (
              <ButtonLink id={REVIEWER_TOUR_TARGETS.reviews.console} to={pathFor("reviewOffice")} variant="secondary">
                <i className="fas fa-table-cells-large" aria-hidden />
                Office console
              </ButtonLink>
            )}
          </>
        }
      />

      <div
        id={REVIEWER_TOUR_TARGETS.reviews.tabs}
        role="tablist"
        aria-label="My Reviews"
        onKeyDown={onTabKeyDown}
        className="mb-4 flex flex-wrap gap-x-6 border-b border-divider"
      >
        {TABS.map((t) => {
          const active = t.key === tab;
          const count = page?.counts[t.key];
          return (
            <button
              key={t.key}
              ref={(el) => {
                tabRefs.current[t.key] = el;
              }}
              id={`${ids}-tab-${t.key}`}
              type="button"
              role="tab"
              aria-selected={active}
              aria-controls={`${ids}-panel`}
              tabIndex={active ? 0 : -1}
              onClick={() => go({ tab: t.key })}
              className={cn(
                "-mb-px inline-flex min-h-11 items-center gap-2 border-b-2 px-1 text-small font-semibold",
                COLOUR_TRANSITION,
                FOCUS_RING,
                active ? "border-accent text-ink" : "border-transparent text-ink-quiet hover:text-accent",
              )}
            >
              {t.label}
              {count != null && " "}
              {count != null && (
                <span className="rounded-full bg-selected px-2 text-label tabular-nums text-ink-quiet">
                  {count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Polite, and always rendered, so a change to it is what gets announced. */}
      <p role="status" aria-live="polite" className="sr-only">
        {announcement}
      </p>

      <div id={`${ids}-panel`} role="tabpanel" aria-labelledby={`${ids}-tab-${tab}`}>
        <div id={REVIEWER_TOUR_TARGETS.reviews.sort} className="mb-4 flex flex-wrap items-center justify-between gap-3">
          {tab === "done" ? (
            <div role="group" aria-label="Filter by outcome" className="flex flex-wrap gap-2">
              {[{ key: null, label: "All" }, ...OUTCOME_FILTERS].map((f) => {
                const count = page?.outcome_counts?.[f.key ?? "all"];
                // A chip that counts nothing cannot change the list (IR-1181). All stays, and
                // so does the chosen outcome, or its filter would be applied and invisible.
                if (f.key != null && outcome !== f.key && !count) return null;
                return (
                  <button
                    key={f.label}
                    type="button"
                    aria-pressed={outcome === f.key}
                    onClick={() => go({ outcome: f.key })}
                    className={chipClass(outcome === f.key)}
                  >
                    {f.label}
                    {count != null && <span className="ml-1.5 tabular-nums text-ink-quiet">{count}</span>}
                  </button>
                );
              })}
            </div>
          ) : (
            // Sorting an empty list changes nothing, so no sort chip is offered over one
            // (IR-1181). Overdue only stays while it is on: it is what emptied the list.
            // The sort orders the list and the filter narrows it, and they combine, so
            // each is named on screen and the filter is drawn as a toggle, not a third
            // sort chip (IR-1243).
            (listed || overdue) && (
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                {listed && (
                  <div role="group" aria-labelledby={`${ids}-sort`} className="flex flex-wrap items-center gap-2">
                    <span id={`${ids}-sort`} className={CONTROL_LABEL}>Sort</span>
                    {SORTS.map((s) => (
                      <button
                        key={s.key}
                        type="button"
                        aria-pressed={view.sort === s.key}
                        onClick={() => go({ sort: s.key })}
                        className={chipClass(view.sort === s.key)}
                      >
                        {s.label}
                      </button>
                    ))}
                  </div>
                )}
                <div
                  role="group"
                  aria-labelledby={`${ids}-filter`}
                  className={cn("flex items-center gap-2", listed && "border-l border-divider pl-4")}
                >
                  <span id={`${ids}-filter`} className={CONTROL_LABEL}>Filter</span>
                  <button
                    type="button"
                    aria-pressed={overdue}
                    onClick={() => go({ overdue: !overdue })}
                    className={toggleClass(overdue)}
                  >
                    <span
                      aria-hidden
                      className={cn(
                        "flex h-4 w-4 shrink-0 items-center justify-center rounded-none border",
                        overdue ? "border-current" : "border-field",
                      )}
                    >
                      {overdue && <i className="fas fa-check text-2xs" />}
                    </span>
                    Overdue only
                  </button>
                </div>
              </div>
            )
          )}

          {coordinatorOffice && (
            <div id={REVIEWER_TOUR_TARGETS.reviews.whose} role="group" aria-label="Whose reviews" className="ml-auto inline-flex gap-1 rounded-control border border-divider bg-selected p-1">
              {[
                { key: null, label: "Mine" },
                { key: coordinatorOffice, label: `All of ${officeLabel}` },
              ].map((choice) => (
                <button
                  key={choice.label}
                  type="button"
                  aria-pressed={office === choice.key}
                  onClick={() => go({ office: choice.key })}
                  className={cn(
                    "min-h-9 px-3 rounded-control text-small font-medium",
                    COLOUR_TRANSITION,
                    FOCUS_RING,
                    office === choice.key ? "bg-surface text-ink shadow-card" : "text-ink-quiet hover:text-accent",
                  )}
                >
                  {choice.label}
                </button>
              ))}
            </div>
          )}
        </div>

        {loading ? (
          <Skeleton rows={3} label="Loading My Reviews…" onRetry={retry} />
        ) : loadError && !page ? (
          loadKind === "interrupted" ? (
            <InterruptedState what="My Reviews" onRetry={retry} />
          ) : loadKind === "unavailable" ? (
            // A refusal: access may have changed since the page opened. There is
            // nothing to retry, so none is offered.
            <EmptyState
              icon="fa-lock"
              title="My Reviews isn't available to you"
              message="Your access to reviews may have changed. Ask the Research and Development Coordinating Office if this is unexpected."
            />
          ) : (
            <EmptyState
              icon="fa-triangle-exclamation"
              tone="error"
              title="Could not load My Reviews"
              message={loadError}
              action={<Button type="button" variant="secondary" onClick={retry}>Try again</Button>}
            />
          )
        ) : rows.length === 0 ? (
          <EmptyState icon={EMPTY_ICON[tab]} {...emptyCopy(tab, outcome, overdue, coordinatorOffice ? officeLabel : undefined, office == null)} />
        ) : (
          <ul id={REVIEWER_TOUR_TARGETS.reviews.list} className="space-y-3">
            {rows.map((r) => (
              <li key={r.key}>
                <ReviewRow
                  row={r}
                  tab={tab}
                  busy={busy === r.key}
                  error={rowErrors[r.key] || null}
                  onClaim={() => claim(r)}
                  onAssign={() => setAssigning(r)}
                />
              </li>
            ))}
          </ul>
        )}

        {loadError && page && (
          <p role="alert" className={cn(LOAD_ERROR, "mt-3")}>
            <i className="fas fa-circle-exclamation mt-0.5" aria-hidden />
            {loadError}
          </p>
        )}

        {tab === "done" && page?.next && !loading && (
          <div className="mt-4 flex justify-center">
            <Button type="button" variant="secondary" onClick={showMore} loading={loadingMore}>
              Show more
            </Button>
          </div>
        )}
      </div>

      {assigning?.assignment != null && (
        <AssignReviewerDialog
          assignmentId={assigning.assignment}
          recordTitle={assigning.title}
          viewerId={viewer?.id ?? null}
          onClose={() => setAssigning(null)}
          onAssigned={assigned}
        />
      )}
      {tour}
    </div>
  );
}

/** A filter or sort chip: pressed is an Ink outline, and its label says what it is. */
function chipClass(pressed: boolean) {
  return cn(
    "min-h-11 md:min-h-9 touch:min-h-11 px-3 rounded-full border text-small font-medium",
    COLOUR_TRANSITION,
    FOCUS_RING,
    pressed ? SELECTED : "border-divider text-ink-quiet hover:border-field",
  );
}

/** An on/off filter: square-cornered with a check box, so it does not read as one more pill (IR-1243). */
function toggleClass(pressed: boolean) {
  return cn(
    "inline-flex min-h-11 md:min-h-9 touch:min-h-11 items-center gap-2 px-3 rounded-control border text-small font-medium",
    COLOUR_TRANSITION,
    FOCUS_RING,
    pressed ? SELECTED : "border-divider text-ink-quiet hover:border-field",
  );
}

/** The visible name of a row of controls. */
const CONTROL_LABEL = "text-label font-semibold uppercase tracking-wide text-ink-quiet";

const EMPTY_ICON: Record<MyReviewsTab, string> = {
  to_review: "fa-inbox",
  in_review: "fa-book-open",
  done:      "fa-check",
};

/** Empty states say what arrives there, not "no data" (ui-ux/16 §5). */
function emptyCopy(
  tab: MyReviewsTab, outcome: string | null, overdue: boolean, office: string | undefined, scopedToMine: boolean,
) {
  if (overdue) {
    return { title: "Nothing overdue", message: "Every review waiting for you is still within its due date." };
  }
  if (tab === "to_review") {
    return {
      title: "Nothing waiting for you",
      message: "When a paper needs your review, it appears here and in your notifications.",
    };
  }
  if (tab === "done" && outcome) {
    const label = OUTCOME_FILTERS.find((f) => f.key === outcome)?.label ?? outcome;
    return { title: `No reviews ended “${label}”`, message: "Choose All to see every finished review." };
  }
  return {
    title: "Nothing here",
    message: scopedToMine && office != null
      ? `Switch to “All of ${office}” to see the office's reviews.`
      : "Reviews move here as they progress.",
  };
}

interface ReviewRowProps {
  row:      MyReviewsRow;
  tab:      MyReviewsTab;
  busy:     boolean;
  error:    string | null;
  onClaim:  () => void;
  onAssign: () => void;
}

function ReviewRow({ row, tab, busy, error, onClaim, onAssign }: ReviewRowProps) {
  // Where the server says it opens: the Review section, or the Overview once published (IR-1135),
  // with the review open, which a published paper shows only when asked (IR-1339).
  const href = reviewHref(row.record, row.opens);
  const routing = routingLine(row);
  const waited = tab !== "done" && row.waiting_days != null ? `Waiting ${waitLabel(row.waiting_days)}` : null;
  const byline = [routing, waited].filter(Boolean).join(" · ");
  const kicker = kickerParts(row);

  const status = (
    <>
      <span className="font-semibold text-ink">{holderLine(row, stripNamesHolder(row))}</span>
      {row.waiting_on && tab !== "done" && <Badge variant="warning">{WAITING_ON_LABEL[row.waiting_on]}</Badge>}
      {/* Overdue is said in words; the badge's tone only repeats it (IR-622). */}
      {row.is_overdue && (
        <Badge variant="danger">
          <i className="fas fa-triangle-exclamation mr-1.5 text-3xs" aria-hidden />
          {overdueLabel(row.overdue_days)}
        </Badge>
      )}
      {tab === "done" && (
        <Badge variant={row.outcome == null ? "default" : "success"}>
          {row.outcome_label ?? "Completed by your office"}
        </Badge>
      )}
    </>
  );

  // A decision's date on Done. On a current tab the due date sits in the kicker, where
  // it may wrap on a phone, as the prototype has it.
  const meta = tab === "done" && row.decided_at ? <span>{formatDate(row.decided_at)}</span> : undefined;
  const due = tab !== "done" && row.due_at ? (
    // Stone even when overdue: the overdue badge says it, and maroon here would
    // be a second maroon beside the card's one action (IR-1290).
    <span className={cn("inline-flex items-center gap-1.5", row.is_overdue && "font-semibold text-ink")}>
      <i className="far fa-calendar" aria-hidden />
      {dueLabel(row.due_at)}
      {row.clock_paused && " · clock paused"}
    </span>
  ) : null;

  // A record waiting on its author shows the badge in place of any action
  // (ADR-032 §9 Amendment); its title still opens it.
  const waiting = tab !== "done" && row.waiting_on != null;
  let actions = null;
  if (waiting || tab === "done") {
    // No action: the badge, or the outcome, says where the record stands.
  } else if (row.kind === "pool") {
    actions = (
      <>
        {row.can_assign && (
          <Button type="button" variant="secondary" size="sm" onClick={onAssign} aria-label={`Assign reviewer: ${row.title}`}>
            Assign reviewer
          </Button>
        )}
        {row.can_claim && (
          <Button type="button" size="sm" onClick={onClaim} loading={busy} aria-label={`Claim review: ${row.title}`}>
            Claim review
          </Button>
        )}
      </>
    );
  } else {
    // A link, not a button: *Open review* is recorded in Paper View alone, so
    // this link says "Examine review" and the two never share a name (IR-1211).
    const label = tab === "in_review" ? "Continue review" : "Examine review";
    actions = (
      <Link
        to={href}
        aria-label={`${label}: ${row.title}`}
        className={cn(
          "inline-flex min-h-9 items-center rounded-control bg-action px-3 text-small font-semibold text-action-ink hover:bg-action-hover",
          COLOUR_TRANSITION,
          FOCUS_RING,
        )}
      >
        {label}
      </Link>
    );
  }

  return (
    <div>
      <ResearchCard
        href={href}
        title={row.title}
        eyebrow={
          <>
            {kicker.length ? kicker.join(" · ") : (row.record_type_name ?? "Unspecified type")}
            {due && <> · {due}</>}
          </>
        }
        meta={meta}
        byline={byline ? <span className="text-ink-quiet">{byline}</span> : undefined}
        status={status}
        footer={hasStrip(row.clearance_strip) ? <ClearanceStrip entries={row.clearance_strip} /> : undefined}
        actions={actions ?? undefined}
      />
      {error && (
        <p role="alert" className={cn(LOAD_ERROR, "mt-2")}>
          <i className="fas fa-circle-exclamation mt-0.5" aria-hidden />
          {error}
        </p>
      )}
    </div>
  );
}
