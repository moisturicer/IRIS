import { TONES } from "@/components/ui/statusTones";
import { cn } from "@/lib/utils";
import type { Opportunity } from "@/types/opportunities";

import { countdown, eventTag, papersClosed } from "./opportunityUtils";

/** A tag: words in a pill, never colour alone. */
const TAG = "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-label font-semibold whitespace-nowrap";

const EVENT_ICON = { happening: "fa-circle-play", upcoming: "fa-calendar", over: "fa-flag-checkered" } as const;

/**
 * Both worded by the server (ADR-050 decision 6). The board shows the event tag only while it runs
 * (IR-764); My Library shows every state (`allEvents`, IR-766).
 */
export function CallTags({ call: o, allEvents = false }: { call: Opportunity; allEvents?: boolean }) {
  const closed = papersClosed(o);
  const chip = countdown(o);
  const eventLabel = allEvents ? o.event_label : eventTag(o);
  const happening = o.event_state === "happening";

  return (
    <p className="flex flex-wrap items-center gap-2">
      <span className={cn(TAG, closed ? TONES.quiet : chip.className)}>
        <i className={cn("fas", closed ? "fa-lock" : "fa-clock")} aria-hidden="true" />
        <span>{o.papers_label}</span>
        {!closed && (
          <>
            <span aria-hidden="true">·</span>
            <span className="font-normal">{chip.label}</span>
          </>
        )}
      </span>
      {eventLabel && (
        <span className={cn(TAG, happening ? TONES.active : TONES.quiet)}>
          <i className={cn("fas", EVENT_ICON[o.event_state ?? "over"])} aria-hidden="true" />
          {eventLabel}
        </span>
      )}
    </p>
  );
}
