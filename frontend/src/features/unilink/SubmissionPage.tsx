/**
 * One of your proposals in UniLink (IR-1469). The proposal is on the left with
 * the teams and papers found for it, and the summary is in a sidebar. A team or
 * a paper opens in the same place, at an address of its own.
 */
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Link, Navigate, useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";

import { PageContainer } from "@/components/layout/PageContainer";
import { ReadFailedState } from "@/components/shared/ReadFailedState";
import { Button, ButtonLink } from "@/components/ui/Button";
import { FOCUS_RING } from "@/components/ui/interaction";
import { Skeleton } from "@/components/ui/Skeleton";
import { NotFoundScreen } from "@/features/errors/NotFoundScreen";
import { usePageTitle } from "@/hooks/useDocumentTitle";
import { useElementWidth } from "@/hooks/useElementWidth";
import { useMediaQuery } from "@/hooks/useMediaQuery";
import { pathFor } from "@/lib/access";
import { cn } from "@/lib/utils";
import type { Submission } from "@/types/unilink";

import { CitationsContext } from "./Cite";
import { DeleteSubmission } from "./DeleteSubmission";
import { Found, rowId } from "./Found";
import { docOf, ProposalView } from "./ProposalView";
import { InlinePanel, SIDE_PANEL_ID, SidePanel } from "./SidePanel";
import { MINE, paperKey, papersOf, sourcesOf, teamKey, teamsOf, type Shown } from "./sources";
import { PaperSummary, PlanSummary, TeamSummary } from "./Summaries";
import { useSubmission } from "./useSubmission";
import { draftOf, type Draft } from "./words";
import { WriteDialog } from "./WriteDialog";

/** The sidebar sits beside the text from this width. */
const BESIDE_PX = 820;

export default function SubmissionPage() {
  const { id = "" } = useParams();
  // Keyed, so Search again opens the new submission with nothing left over from the old one.
  return <OneSubmission key={id} id={id} />;
}

function OneSubmission({ id }: { id: string }) {
  const { status, error, retry, submission, unavailable } = useSubmission(id);

  if (unavailable) return <NotFoundScreen subject="Submission" />;
  if (status === "loading") return <PageContainer><Skeleton rows={4} label="Opening your proposal…" onRetry={retry} /></PageContainer>;
  if (!submission) {
    return (
      <PageContainer>
        <ReadFailedState interrupted={status === "interrupted"} what="proposal" title="Your proposal didn't load"
          lead="It's still saved." error={error} onRetry={retry} />
      </PageContainer>
    );
  }
  return <Workspace submission={submission} />;
}

/** Everything that can be opened from the page, in the order it is listed. */
function resultsOf(submission: Submission): Exclude<Shown, { kind: "mine" }>[] {
  return [
    ...teamsOf(submission).map((match) => ({ kind: "team" as const, owner: teamKey(match), match })),
    ...papersOf(submission).map((found) => ({ kind: "paper" as const, owner: paperKey(found), found })),
  ];
}
const addressOf = (shown: Shown) => (shown.kind === "mine" ? "?" : `?${shown.owner.replace("-", "=")}`);

function Workspace({ submission }: { submission: Submission }) {
  const navigate = useNavigate();
  const { pathname, search, state, key } = useLocation();
  const [params] = useSearchParams();
  const [measure, width] = useElementWidth<HTMLDivElement>();
  const small = useMediaQuery("(max-width: 899px)");
  const covering = width > 0 ? width < BESIDE_PX : small;
  // `null` is the default: open beside the page, closed where it would cover it.
  const [open, setOpen] = useState<boolean | null>(null);
  const [opener, setOpener] = useState<HTMLButtonElement | null>(null);
  const [writing, setWriting] = useState(false);

  const results = resultsOf(submission);
  const asked = params.get("team") ? `team-${params.get("team")}` : params.get("paper") ? `paper-${params.get("paper")}` : MINE;
  const chosen = results.find((one) => one.owner === asked);
  const shown: Shown = chosen ?? { kind: "mine", owner: MINE };
  const at = chosen ? results.indexOf(chosen) : -1;

  // A number followed is a step in the browser's history, so Back returns to it.
  const sources = sourcesOf(submission, shown);
  const wantedCite = (state as { cite?: number } | null)?.cite ?? null;
  const cite = wantedCite && sources[wantedCite - 1] ? wantedCite : null;
  const source = cite ? sources[cite - 1] : null;
  const onPage: Shown = source?.owner === MINE ? { kind: "mine", owner: MINE } : shown;

  const doc = docOf(submission, onPage);
  const about = docOf(submission, shown);
  usePageTitle(about.title);

  const heading = useRef<HTMLHeadingElement>(null);
  const mark = useRef<HTMLElement>(null);
  const followedFrom = useRef<HTMLElement | null>(null);
  const before = useRef<{ owner: string; cite: number | null }>({ owner: shown.owner, cite });
  /** Where each view was scrolled to when it was left. */
  const places = useRef<Record<string, number>>({});
  const leave = () => { if (cite === null) places.current[shown.owner] = window.scrollY; };

  const back = useCallback(() => {
    if (key === "default") navigate(search || pathname, { replace: true, state: null });
    else navigate(-1);
  }, [key, navigate, pathname, search]);
  const follow = useCallback((number: number, from: HTMLElement) => {
    // The number being read leads back, as a second press of a switch does.
    if (number === cite) return back();
    followedFrom.current = from;
    navigate(search || pathname, { state: { cite: number }, replace: cite !== null });
  }, [back, cite, navigate, pathname, search]);
  const citations = useMemo(() => ({ sources, active: cite, follow }), [cite, follow, sources]);

  // Where the page and focus go as one view gives way to another.
  useEffect(() => {
    const last = before.current;
    before.current = { owner: shown.owner, cite };
    if (last.owner !== shown.owner) {
      setOpen((now) => (covering ? null : now));
      if (shown.kind === "mine" && places.current[MINE] !== undefined) {
        window.scrollTo(0, places.current[MINE]);
        document.getElementById(rowId(last.owner))?.querySelector("a")?.focus({ preventScroll: true });
      } else {
        window.scrollTo(0, 0);
        heading.current?.focus({ preventScroll: true });
      }
    } else if (cite !== null && cite !== last.cite) {
      mark.current?.focus({ preventScroll: true });
      mark.current?.scrollIntoView?.({ block: "center" });
    } else if (cite === null && last.cite !== null) {
      window.scrollTo(0, places.current[shown.owner] ?? 0);
      // In the page, the summary is drawn again on return, so its number is a new button.
      const from = followedFrom.current;
      (from?.isConnected ? from : document.querySelector<HTMLElement>(`[aria-label^="Source ${last.cite},"]`))?.focus({ preventScroll: true });
    }
  }, [shown.owner, shown.kind, cite, covering]);

  useEffect(() => { setOpen(null); }, [covering]);

  // Escape returns from a cited sentence, unless a dialog is open.
  useEffect(() => {
    if (cite === null) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !event.defaultPrevented && !document.querySelector('[role="dialog"]')) back();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [cite, back]);

  if (asked !== MINE && !chosen && submission.state === "done") return <Navigate to={pathname} replace />;

  // A team's or a paper's summary is part of the page where there is no room beside it.
  const inline = covering && shown.kind !== "mine";
  const isOpen = inline ? cite !== null : open ?? !covering;
  const tucked = covering && isOpen && cite !== null;
  const own = submission.proposal;
  const edit = own ? undefined : (change: (draft: Draft) => Draft = (draft) => draft) =>
    navigate(pathFor("unilink"), { state: { draft: change(draftOf(submission)) } });
  const panel = summaryOf(submission, shown, edit, () => setWriting(true));

  return (
    <CitationsContext.Provider value={citations}>
      <div ref={measure} className="relative [container-name:reading] [container-type:inline-size]" onClickCapture={leave}>
        <div className="sticky top-0 z-30 flex h-14 items-center gap-1 border-b border-divider/70 bg-disabled-surface px-3 reading-split:px-5"
          {...(covering && isOpen && !tucked && panel ? { inert: "" } : {})}>
          <Link to={chosen ? pathname : pathFor("unilink")}
            className={cn("-ml-1 inline-flex min-h-11 min-w-0 items-center gap-2 rounded-control px-2 text-small font-medium text-ink-quiet hover:text-accent", FOCUS_RING)}>
            <i className="fas fa-chevron-left text-2xs" aria-hidden />{chosen ? "Your proposal" : "UniLink"}
          </Link>
          <span className="flex-1" />
          {panel && !inline && (
            <Button ref={setOpener} type="button" variant="outline" className={cn("mr-1 bg-surface", isOpen && "hidden")}
              onClick={() => { setOpen(true); if (!covering) window.setTimeout(() => document.getElementById(SIDE_PANEL_ID)?.focus()); }}>
              <i className="fas fa-link text-small text-accent" aria-hidden />{panel.title}
            </Button>
          )}
          {chosen ? (
            <nav aria-label="Results" className="flex items-center">
              <Step to={results[at - 1]} label="Previous result" icon="fa-chevron-up" />
              <span className="px-1 text-small tabular-nums text-ink-quiet">{at + 1} of {results.length}</span>
              <Step to={results[at + 1]} label="Next result" icon="fa-chevron-down" />
            </nav>
          ) : (
            <>
              {edit && <Button type="button" variant="ghost" onClick={() => edit()}><i className="fas fa-pen text-small" aria-hidden /><span className="sr-only reading-split:not-sr-only">Edit</span></Button>}
              {own && <ButtonLink to={`/records/${own.id}`} variant="ghost">Open in IRIS</ButtonLink>}
              <DeleteSubmission item={submission} onDeleted={() => navigate(pathFor("unilink"))} />
            </>
          )}
        </div>

        <div className="flex items-start">
          <div className="min-w-0 flex-1 px-4 pb-16 pt-6 reading-split:px-8" {...(covering && isOpen && !tucked && panel ? { inert: "" } : {})}>
            <div className="mx-auto max-w-[52rem]">
              {onPage.owner !== shown.owner && (
                <button type="button" onClick={back}
                  className={cn("mb-3 inline-flex min-h-11 max-w-full items-center gap-2 rounded-control text-left text-small font-semibold text-accent underline-offset-2 hover:underline", FOCUS_RING)}>
                  <i className="fas fa-reply text-2xs" aria-hidden /><span className="min-w-0 break-words">Back to {about.title}</span>
                </button>
              )}
              <ProposalView ref={heading} doc={doc} cited={source?.quote ?? null} markRef={mark} onReturn={back} showReturn={!covering} folds={shown.kind === "mine"}
                summary={inline && onPage.owner === shown.owner && panel && <InlinePanel title={panel.title} action={panel.action}>{panel.body}</InlinePanel>} />
              {shown.kind === "mine" && <Found submission={submission} onEdit={edit && (() => edit())} />}
            </div>
          </div>
          {panel && (!inline || tucked) && (
            <SidePanel title={panel.title} about={shown.kind === "mine" ? undefined : about.title} open={isOpen} onOpenChange={setOpen} opener={opener}
              covering={covering} tucked={tucked} onRestore={back} workspaceWidth={width} action={panel.action}>
              {panel.body}
            </SidePanel>
          )}
        </div>
      </div>
      {writing && shown.kind === "team" && <WriteDialog submission={submission} match={shown.match} onClose={() => setWriting(false)} />}
    </CitationsContext.Provider>
  );
}

function Step({ to, label, icon }: { to?: Shown; label: string; icon: string }) {
  const look = "inline-flex size-11 items-center justify-center rounded-control lg:size-9 touch:size-11";
  if (!to) return <span aria-hidden className={cn(look, "text-ink-quiet/40")}><i className={`fas ${icon} text-xs`} /></span>;
  // Replaced, so Back leads to your proposal and not through every result.
  return (
    <Link to={addressOf(to)} replace aria-label={label} title={label} className={cn(look, "text-ink-quiet hover:bg-selected hover:text-ink", FOCUS_RING)}>
      <i className={`fas ${icon} text-xs`} aria-hidden />
    </Link>
  );
}

/** The sidebar's name, lines and one action. `null` while there is nothing to say yet. */
function summaryOf(
  submission: Submission, shown: Shown, edit: ((change: (draft: Draft) => Draft) => void) | undefined, write: () => void,
): { title: string; body: ReactNode; action?: ReactNode } | null {
  if (shown.kind === "team") {
    return {
      title: "How you fit", body: <TeamSummary key={shown.owner} submission={submission} match={shown.match} />,
      action: <Button type="button" size="page" className="mb-2 w-full" onClick={write}><i className="fas fa-pen" aria-hidden />Draft a message</Button>,
    };
  }
  if (shown.kind === "paper") {
    return {
      title: "Why this paper", body: <PaperSummary found={shown.found} />,
      action: <ButtonLink to={`/records/${shown.found.paper.id}`} size="page" className="mb-2 w-full">Open the paper</ButtonLink>,
    };
  }
  return submission.gaps && { title: "Your plan", body: <PlanSummary submission={submission} onAdd={edit} /> };
}
