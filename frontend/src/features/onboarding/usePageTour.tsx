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

/** Where focus goes when a self-started tour closes. */
const MAIN_ID = "main-content";

interface Options {
  /**
   * A tour never starts before the first read finishes: `GuidedTour` closes itself with no target on
   * screen, which would use the tour up.
   */
  ready: boolean;
  steps: readonly TourStep[];
  container?: Element | null;
  /** `false`: never starts by itself; the page offers it (`usePageTourOffer`). `?tour=` still starts it. */
  auto?: boolean;
  /** `false` offers and starts nothing, even from `?tour=` (IR-1206). */
  enabled?: boolean;
  /** However it closed. */
  onClosed?: () => void;
}

export interface PageTourOffer {
  tour: ReactNode;
  offered: boolean;
  start: (opener: HTMLElement | null) => void;
  /** Uses the offer up on the account, as seeing the tour does. */
  dismiss: () => void;
}

/**
 * A guided tour of one page (IR-1342). Returns the tour, or `null`.
 *
 * Starts by itself the first time its audience (`tourPages.ts`) opens the page, once `ready`; `?tour=<key>`
 * starts it again and is then removed. It is marked seen when closed or left open on leaving, only if a
 * step showed, and optimistically, so a flaky network never replays it. One at a time: Publish opening over
 * it closes it unmarked. "Don't show tours again" stops self-start only. A tour from Help's list returns
 * there when ended with Skip, Escape or Done (IR-1384); a self-started one never moves the student.
 */
export function usePageTour(key: TourKey, options: Options): ReactNode {
  return usePageTourOffer(key, options).tour;
}

/**
 * `usePageTour` for a page that draws its own offer and start button (IR-1396), with the same rules. The
 * button works whatever the account holds, for anyone `enabled` lets in.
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

  const isFor = enabled && isTourFor(key, { role: user?.role_name, reviewAccess: user?.review_access });
  // A payload without the field is not "seen nothing": start no tour on it.
  const seen = markedHere || !user?.tours_seen || user.tours_seen.includes(key);
  const off = user?.tours_off === true;
  const navigate = useNavigate();
  const asked = params.get(TOUR_PARAM) === key;
  const publishOpen = key !== "publish" && params.has(PUBLISH_PARAM);
  const running = active === key;

  const [forced, setForced] = useState(false);
  // Ending it goes back to Help's list (IR-1384).
  const fromList = useRef(false);
  // Publish opened over this tour: it waits for the next visit.
  const [interrupted, setInterrupted] = useState(false);
  const shown = useRef(false);
  const [ticked, setTicked] = useState(false);
  const tickedRef = useRef(false);
  tickedRef.current = ticked;
  const opener = useRef<HTMLElement | null>(null);
  const stepsRef = useRef(steps);
  stepsRef.current = steps;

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
    // Targets not drawn yet (a child still reading): start as soon as one is.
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

  // Its steps left the screen.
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

  // One tour at a time: close unmarked.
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

  // No account check, since asking is the reason; one tour at a time still holds.
  const startHere = useCallback((from: HTMLElement | null) => {
    if (!enabled) return;
    opener.current = from;
    shown.current = false;
    fromList.current = false;
    if (start(key)) setTicked(useAuthStore.getState().user?.tours_off === true);
  }, [enabled, key, start]);

  const offered = !auto && isFor && ready && !seen && !off && !forced && active === null;

  // Hidden in the render that opens Publish, so focus is handed back before the dialog takes it.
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
