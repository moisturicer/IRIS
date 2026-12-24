import { useEffect, useId, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";

import { reviewsApi } from "@/api/reviews";
import { CHECKBOX } from "@/components/ui/fieldClasses";
import { FOCUS_RING } from "@/components/ui/interaction";
import { reviewHref } from "@/features/records/capabilities";
import { pathFor } from "@/lib/access";
import { cn } from "@/lib/utils";
import { useAuthStore } from "@/store/auth.store";

import { TOUR_PARAM } from "./tourKeys";
import { toursFor } from "./tourPages";
import { saveToursOff, TOURS_OFF_LABEL, type TourReturnState } from "./toursOff";

/**
 * Settings › Help's "Guided tours": the one place a tour is taken again, via `?tour=<key>`; it lists only
 * the reader's own. A tour taken from here returns here (IR-1384).
 */
export function GuidedToursHelp() {
  const off = useAuthStore((s) => s.user?.tours_off === true);
  const role = useAuthStore((s) => s.user?.role_name);
  const reviewAccess = useAuthStore((s) => s.user?.review_access);
  const [saving, setSaving] = useState(false);
  const [said, setSaid] = useState("");
  const helpId = useId();
  const returned = (useLocation().state as Partial<TourReturnState> | null)?.tourReturned;
  const returnedLink = useRef<HTMLAnchorElement>(null);

  useEffect(() => {
    returnedLink.current?.focus();
  }, [returned]);

  const change = async (next: boolean) => {
    setSaving(true);
    setSaid("");
    const saved = await saveToursOff(next);
    setSaving(false);
    setSaid(!saved
      ? `Could not save ${TOURS_OFF_LABEL}. Try again.`
      : next
        ? "Saved. Tours won't start by themselves."
        : "Saved. Tours start again on the pages you haven't toured.");
  };

  return (
    <>
      <p>
        The first time you open each of these, a short tour shows what it is for and how to use it.
        Take any of them again here.
      </p>
      <div className="mt-3">
        <label className="flex min-h-11 cursor-pointer items-center gap-2.5 font-semibold text-ink">
          <input type="checkbox" checked={off} disabled={saving} aria-describedby={helpId}
            onChange={(event) => void change(event.target.checked)}
            className={cn(CHECKBOX, "shrink-0", FOCUS_RING)} />
          {TOURS_OFF_LABEL}
        </label>
        <p id={helpId} className="ml-[1.625rem] text-small text-ink-quiet">
          Ticked, no tour starts by itself when you open a page. The links below work either way.
        </p>
        {/* A div, not a p: Help spaces paragraphs apart. */}
        <div role="status" className="ml-[1.625rem] min-h-5 text-small text-ink-quiet">{said}</div>
      </div>
      <ul>
        {toursFor({ role, reviewAccess }).map(({ key, page, href }) => key === "review" ? (
          <li key={key}><ReviewWorkspaceRow page={page} focus={returned === key} /></li>
        ) : (
          <li key={key}>
            <strong className="font-semibold text-ink">{page}</strong>{" "}
            <Link to={href} ref={key === returned ? returnedLink : undefined} className="font-medium text-accent underline underline-offset-2">
              Take the tour{" "}<span className="sr-only">of {page}</span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}

const TAKE_LINK = "font-medium text-accent underline underline-offset-2";

/**
 * The Review workspace has no address of its own (IR-1396), so this opens the first paper waiting in My
 * Reviews.
 */
function ReviewWorkspaceRow({ page, focus }: { page: string; focus: boolean }) {
  const [href, setHref] = useState<string | null | undefined>(undefined);
  const link = useRef<HTMLAnchorElement>(null);

  useEffect(() => {
    let live = true;
    (async () => {
      for (const tab of ["to_review", "in_review"] as const) {
        const { data } = await reviewsApi.mine({ tab });
        const first = data.rows[0];
        if (first) return `${reviewHref(first.record, first.opens)}&${TOUR_PARAM}=review`;
      }
      return null;
    })().then(
      (found) => { if (live) setHref(found); },
      () => { if (live) setHref(null); },
    );
    return () => { live = false; };
  }, []);

  useEffect(() => {
    if (focus && href) link.current?.focus();
  }, [focus, href]);

  return (
    <>
      <strong className="font-semibold text-ink">{page}</strong>{" "}
      {href ? (
        <Link to={href} ref={link} className={TAKE_LINK}>
          Take the tour{" "}<span className="sr-only">of {page}</span>
        </Link>
      ) : href === null ? (
        <span className="text-ink-quiet">
          Open a paper you review to take it, from{" "}
          <Link to={pathFor("reviewQueue")} className={TAKE_LINK}>My Reviews</Link>.
        </span>
      ) : null}
    </>
  );
}
