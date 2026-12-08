import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { accountsApi } from "@/api/accounts";
import { GuidedTour } from "@/components/tour/GuidedTour";
import { reachable } from "@/components/tour/reachable";
import type { TourStep } from "@/components/tour/types";
import { PUBLISH_PARAM } from "@/features/publish/publishLink";
import { useAuthStore } from "@/store/auth.store";
import { useUIStore } from "@/store/ui.store";

import { TOUR_PARAM, type TourKey } from "./tourKeys";
import { isTourFor, tourOf } from "./tourPages";
import {
  GUIDED_TOURS_HREF,
  saveToursOff,
  TOURS_OFF_LABEL,
  TOURS_SETTINGS_HREF,
  type TourReturnState,
} from "./toursOff";
import { useTourSession } from "./tourSession";

/** The app shell's `main`, where focus goes when a tour that started by itself closes. */
const MAIN_ID = "main-content";

interface Options {
  /**
   * The page has settled: its first read has finished. A tour never starts
   * before, because `GuidedTour` closes itself when no target is on screen,
   * and that would use the tour up on a page still loading (AC 6).
   */
  ready: boolean;
  steps: readonly TourStep[];
  /** Where to draw it; a dialog's panel for Publish (see `GuidedTour`). */
  container?: Element | null;
  /**
   * `false`: the tour never starts by itself; it is offered instead, and the
   * page draws the offer (`usePageTourOffer`). Help's `?tour=` still starts it.
   * The Review workspace's (IR-1396). Default `true`.
   */
  auto?: boolean;
  /** `false` offers and starts nothing, not even from `?tour=` (the author's own view, IR-1206). */
  enabled?: boolean;
  /** After the tour closes, however it closed; the page may move focus. */
  onClosed?: () => void;
}

/** What a page that offers its tour, instead of starting it, draws from. */
export interface PageTourOffer {
  tour: ReactNode;
  /** Show the offer: the tour is for this reader, unseen, tours are on and none is running. */
  offered: boolean;
  /** Start it now, from the page's own button; focus goes back to `opener`. */
  start: (opener: HTMLElement | null) => void;
  /** Not now: uses the offer up on the account, as seeing the tour does. */
  dismiss: () => void;
}

/**
 * A guided tour of one page (IR-1342). Returns the tour, or `null`.
 *
 * It starts by itself the first time someone the tour is for opens the page,
 * once the page is `ready` and one of its steps is on screen. Who it is for is
 * the tour table's row (`tourPages.ts`, IR-1392): Students for the student
 * tours; never anyone else, nor an account still waiting for a role (AC 4). Settings › Help starts it again
 * with `?tour=<key>`, seen or not (AC 5); the parameter is then removed, so
 * Back does not replay it.
 *
 * It is marked seen on the account when the student closes it (Skip tour,
 * Escape or Done) or leaves the page with it open, and only if a step was
 * shown (AC 6). Marking is optimistic: if the request fails, this session
 * still counts it as seen, so a flaky network never replays a tour.
 *
 * One tour at a time: a page's tour waits while Publish is open, and Publish
 * opening over it closes it without marking it, so it comes back on the
 * page's next visit.
 *
 * "Don't show tours again" (IR-1349): while the account has it set, no tour
 * starts by itself; Help's `?tour=` still starts one. The card shows it as a
 * tickbox, and whatever it holds is saved when a tour that showed a step
 * closes, as `tours_seen` is. Ticking it says so in a toast that opens
 * Settings › Help, where it is turned back on.
 *
 * A tour started from Help's list (`?tour=`) goes back to the list when the
 * student ends it with Skip tour, Escape or Done (IR-1384), naming itself in
 * the router state so the list focuses its link. Leaving the page, Publish
 * opening over it, or its steps leaving the screen close it where it is. A
 * tour that started by itself never moves the student. Coming back, the
 * "Don't show tours again" toast has no Open Settings: they are already there.
 */
export function usePageTour(key: TourKey, options: Options): ReactNode {
  return usePageTourOffer(key, options).tour;
}

/**
 * `usePageTour`, for a page that draws its own offer and start button (the
 * Review workspace, IR-1396). Everything else is the same rule: once per
 * account, "Don't show tours again", one tour at a time, back to Help's list
 * when Help started it. A page's own start button works whatever the account
 * holds, for anyone `enabled` lets in.
 */
export function usePageTourOffer(
  key: TourKey,
  { ready, steps, container, auto = true, enabled = true, onClosed }: Options,
): PageTourOffer {
  const user = useAuthStore((s) => s.user);
  const [params, setParams] = useSearchParams();
  const active = useTourSession((s) => s.active);
  const markedHere = useTourSession((s) => s.marked.has(key));
  const start = useTourSession((s) => s.start);
  const stop = useTourSession((s) => s.stop);

  // Only the roles the tour table names (IR-1392).
  const isFor = enabled && isTourFor(key, { role: user?.role_name, reviewAccess: user?.review_access });
  // A payload without the field is not "seen nothing": start no tour on it.
  const seen = markedHere || !user?.tours_seen || user.tours_seen.includes(key);
  const off = user?.tours_off === true;
  const navigate = useNavigate();
  const asked = params.get(TOUR_PARAM) === key;
  const publishOpen = key !== "publish" && params.has(PUBLISH_PARAM);
  const running = active === key;

  const [forced, setForced] = useState(false);
  // Started from Help's list: ending it goes back there (IR-1384).
  const fromList = useRef(false);
  // Publish opened over this tour: it waits for the page's next visit.
  const [interrupted, setInterrupted] = useState(false);
  const shown = useRef(false);
  // The card's "Don't show tours again", as the student left it.
  const [ticked, setTicked] = useState(false);
  const tickedRef = useRef(false);
  tickedRef.current = ticked;
  const opener = useRef<HTMLElement | null>(null);
  const stepsRef = useRef(steps);
  stepsRef.current = steps;

  // Settings › Help's link: take it, then take it out of the address.
  useEffect(() => {
    if (!asked || !enabled) return;
    setForced(true);
    fromList.current = true;
    setParams((prev) => {
      const next = new URLSearchParams(prev);
      next.delete(TOUR_PARAM);
      return next;
    }, { replace: true });
  }, [asked, enabled, setParams]);

  const wanted = isFor && ready && !publishOpen && !interrupted && active === null && (forced || (auto && !seen && !off));

  useEffect(() => {
    if (!wanted) return;
    const tryStart = () => {
      if (!stepsRef.current.some((s) => reachable(s.target))) return false;
      const focused = document.activeElement;
      opener.current = focused instanceof HTMLElement && focused !== document.body
        ? focused
        : container
          ? container.closest<HTMLElement>('[role="dialog"]')
          : document.getElementById(MAIN_ID);
      shown.current = false;
      if (start(key)) {
        setForced(false);
        setTicked(useAuthStore.getState().user?.tours_off === true);
      }
      return true;
    };
    if (tryStart()) return;
    // The page is ready but its targets are not drawn yet (a child still
    // reading): start as soon as one is.
    const observer = new MutationObserver(() => {
      if (tryStart()) observer.disconnect();
    });
    observer.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["id", "inert", "aria-hidden"] });
    return () => observer.disconnect();
  }, [wanted, key, start, container]);

  const markSeen = useCallback(() => {
    useTourSession.getState().mark(key);
    const current = useAuthStore.getState().user;
    if (!current || current.tours_seen?.includes(key)) return;
    const { updateUser } = useAuthStore.getState();
    updateUser({ ...current, tours_seen: [...(current.tours_seen ?? []), key] });
    accountsApi.markTourSeen(key).then(({ data }) => {
      const now = useAuthStore.getState().user;
      if (now && now.id === current.id && Array.isArray(data?.tours_seen)) {
        useAuthStore.getState().updateUser({ ...now, tours_seen: data.tours_seen });
      }
    }).catch(() => {
      /* Still seen for this session (`useTourSession.marked`); the next session asks again. */
    });
  }, [key]);

  // Saved as the tour closes, and only when it changed.
  const saveTicked = useCallback((returning = false) => {
    const value = tickedRef.current;
    if (value === (useAuthStore.getState().user?.tours_off === true)) return;
    const { addToast } = useUIStore.getState();
    void saveToursOff(value).then((saved) => {
      if (!saved) {
        addToast({ type: "error", message: `Could not save ${TOURS_OFF_LABEL}. Try again in Settings › Help.` });
      } else if (value && returning) {
        addToast({ type: "info", message: "Tours won't start by themselves. Turn them back on here." });
      } else if (value) {
        addToast({
          type: "info",
          message: "Tours won't start by themselves. Turn them back on in Settings › Help.",
          action: { label: "Open Settings", onClick: () => navigate(TOURS_SETTINGS_HREF) },
        });
      }
    });
  }, [navigate]);

  // Closed where it is: its steps left the screen.
  const onClosedRef = useRef(onClosed);
  onClosedRef.current = onClosed;
  const close = useCallback((returning = false) => {
    stop(key);
    fromList.current = false;
    if (shown.current) {
      markSeen();
      saveTicked(returning);
    }
    onClosedRef.current?.();
  }, [key, stop, markSeen, saveTicked]);
  // Skip tour, Escape or Done: a tour from Help's list goes back to it.
  const end = useCallback(() => {
    const returning = fromList.current;
    close(returning);
    if (returning) {
      const state: TourReturnState = { tourReturned: key };
      navigate(GUIDED_TOURS_HREF, { state });
    }
  }, [close, key, navigate]);
  const lost = useCallback(() => close(), [close]);
  const onShown = useCallback(() => { shown.current = true; }, []);

  // Publish opened over the page: close this tour unmarked (one tour at a time).
  useEffect(() => {
    if (running && publishOpen) {
      stop(key);
      fromList.current = false;
      setInterrupted(true);
    }
  }, [running, publishOpen, key, stop]);

  // Leaving the page with the tour open counts, if a step was shown.
  const markRef = useRef(markSeen);
  markRef.current = markSeen;
  const saveRef = useRef(saveTicked);
  saveRef.current = saveTicked;
  useEffect(() => () => {
    const session = useTourSession.getState();
    if (session.active !== key) return;
    session.stop(key);
    if (shown.current) {
      markRef.current();
      saveRef.current();
    }
  }, [key]);

  // The page's own button (Start tour, Take a tour): no account check, since
  // asking for it is the reason; one tour at a time still holds.
  const startHere = useCallback((from: HTMLElement | null) => {
    if (!enabled) return;
    opener.current = from;
    shown.current = false;
    fromList.current = false;
    if (start(key)) setTicked(useAuthStore.getState().user?.tours_off === true);
  }, [enabled, key, start]);

  const offered = !auto && isFor && ready && !seen && !off && !forced && active === null;

  // Hidden in the same render Publish opens, so this tour hands focus back
  // before the dialog takes it, never after.
  const tour = !running || publishOpen ? null : (
    <GuidedTour
      steps={steps}
      label={tourOf(key)?.label ?? ""}
      opener={opener.current}
      onClose={end}
      onLost={lost}
      onShown={onShown}
      container={container}
      optOut={{ label: TOURS_OFF_LABEL, checked: ticked, onChange: setTicked }}
    />
  );
  return { tour, offered, start: startHere, dismiss: markSeen };
}
