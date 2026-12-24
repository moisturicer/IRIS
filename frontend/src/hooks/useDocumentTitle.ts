import { useEffect } from "react";
import { useMatches } from "react-router-dom";

import type { RouteHandle } from "@/components/layout/routeHandle";
import { usePageTitleStore } from "@/store/pageTitle.store";

const SUFFIX = "IRIS";

export function formatDocumentTitle(page: string | null | undefined): string {
  const name = page?.trim();
  return name ? `${name} · ${SUFFIX}` : SUFFIX;
}

/** The deepest route's `handle.title`, unless the page published something more specific (IR-1073). */
export function useRouteDocumentTitle(): void {
  const matches = useMatches();
  const override = usePageTitleStore((s) => s.override);
  const named = [...matches]
    .reverse()
    .map((m) => {
      return (m.handle as RouteHandle | undefined)?.title;
    })
    .find(Boolean);
  const title = formatDocumentTitle(override ?? named);

  useEffect(() => {
    document.title = title;
  }, [title]);
}

/** Names the page more exactly than its route can; cleared when the page goes. */
export function usePageTitle(title: string | null | undefined): void {
  const set = usePageTitleStore((s) => s.set);
  useEffect(() => {
    if (!title) return;
    set(title);
    return () => {
      if (usePageTitleStore.getState().override === title) set(null);
    };
  }, [title, set]);
}
