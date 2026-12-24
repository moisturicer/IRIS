/**
 * A handbook page: a Contents rail beside one column (Guidelines, Setup, Workflow analytics). Guidelines
 * and Setup are one page in read and edit modes.
 *
 * It is a container named `handbook`: the rail sits beside the column from 52rem of its own width,
 * because the sidebar narrows the room too. The caller owns the rail's semantics (`nav` or `tablist`).
 */
import { useEffect, useState, type ReactNode } from "react";

import { HERE } from "@/components/ui/highlightRoles";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";

export function Handbook({ rail, children }: { rail: ReactNode; children: ReactNode }) {
  return (
    <div className="[container-type:inline-size] [container-name:handbook]">
      <div className="grid gap-y-6 handbook-wide:grid-cols-[13rem_minmax(0,1fr)] handbook-wide:gap-x-12">
        <div className="handbook-wide:sticky handbook-wide:top-6 handbook-wide:self-start">{rail}</div>
        <div className="min-w-0">{children}</div>
      </div>
    </div>
  );
}

/** The rail's caption, e.g. "Record types". Plain words, sentence case. */
export function RailCaption({ id, children }: { id?: string; children: ReactNode }) {
  return (
    <p id={id} className="mb-2 hidden text-small font-medium text-ink-quiet handbook-wide:block">
      {children}
    </p>
  );
}

export const RAIL_LIST = "flex flex-wrap gap-2 handbook-wide:flex-col handbook-wide:gap-0.5";

/** One rail item. The current one takes the Here look (IR-1097): never maroon. */
export function railItemClass(here: boolean): string {
  return cn(
    "block rounded-full px-3 py-1.5 text-small ring-1 ring-divider touch:min-h-11 touch:py-2.5",
    "handbook-wide:rounded-control handbook-wide:py-2 handbook-wide:ring-0",
    here
      ? HERE
      : "font-medium text-ink hover:bg-disabled-surface hover:text-ink",
    COLOUR_TRANSITION,
    FOCUS_RING,
  );
}

/** The last section whose top has passed a quarter of the way down the window, else the first. */
export function useSectionInView(ids: string[]): string | null {
  const [current, setCurrent] = useState<string | null>(ids[0] ?? null);
  const key = ids.join("|");

  useEffect(() => {
    setCurrent(ids[0] ?? null);
    if (typeof window === "undefined" || typeof IntersectionObserver === "undefined" || ids.length === 0) return;
    const pick = () => {
      const line = window.innerHeight * 0.25;
      let found = ids[0];
      for (const id of ids) {
        const el = document.getElementById(id);
        if (el && el.getBoundingClientRect().top <= line) found = id;
      }
      // At the very bottom the last section may never reach the line.
      if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) {
        found = ids[ids.length - 1];
      }
      setCurrent(found);
    };
    const observer = new IntersectionObserver(pick, { rootMargin: "0px 0px -60% 0px", threshold: [0, 1] });
    for (const id of ids) {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    }
    window.addEventListener("scroll", pick, { passive: true });
    pick();
    return () => {
      observer.disconnect();
      window.removeEventListener("scroll", pick);
    };
    // `key` stands for `ids`, whose identity changes every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return current;
}
