import { useEffect } from "react";
import { Outlet } from "react-router-dom";

import { ReadFailedState } from "@/components/shared/ReadFailedState";
import { Spinner } from "@/components/ui/Spinner";
import { NotFoundScreen } from "@/features/errors/NotFoundScreen";
import { useUniLinkStore } from "@/store/unilink.store";

/**
 * UniLink's pages, while the server has UniLink on (IR-1458). Off, they are the
 * same Page not found as any unknown address, as its API's 404 is.
 */
export function UniLinkRoute() {
  const availability = useUniLinkStore((s) => s.availability);
  const check = useUniLinkStore((s) => s.check);
  useEffect(() => { void check(); }, [check]);

  if (availability === "on") return <Outlet />;
  if (availability === "off") return <NotFoundScreen />;
  if (availability === "failed") {
    return <ReadFailedState interrupted={false} what="this page" title="This page didn't load"
      message="IRIS didn't answer. Try again." onRetry={() => void check()} />;
  }
  return <div className="flex min-h-52 items-center justify-center"><Spinner size="lg" label="Opening the page" /></div>;
}
