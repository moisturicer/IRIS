/**
 * A citation re-resolved from the address it landed with (IR-578). After a reload, router state is not trusted:
 * the address holds ids only, and the owner-scoped Conversation API returns the Turn as this reader may read it now,
 * so nothing highlights what they may no longer see or draws from another Manuscript version.
 */
import { useEffect, useState } from "react";

import { aiApi } from "@/api/ai";
import { hasCitationQuote, type AnswerReference } from "@/lib/citedPage";
import type { Citation } from "@/types/ai";

export type CitationResolution =
  /** Nothing to re-resolve: no reference, or a trusted citation in hand. */
  | { status: "none" }
  | { status: "loading" }
  /** The passage as it reads now, regions included. */
  | { status: "passage"; citation: Citation }
  /** Still this Record, but the passage changed since; `page` is where it was. */
  | { status: "changed"; page: number | null }
  /** The answer is there, but this citation is not one of its readable ones. */
  | { status: "missing" }
  /** The citation is there, but points at another paper than this one. */
  | { status: "elsewhere" }
  /** No such Conversation or Turn for this reader: there is no answer to go back to. */
  | { status: "gone" };

export function useCitationReference(
  reference: AnswerReference | null,
  recordId: number | null,
): CitationResolution {
  const [resolution, setResolution] = useState<CitationResolution>({ status: "none" });
  const conversationId = reference?.conversationId ?? null;
  const turnId = reference?.turnId ?? null;
  const marker = reference?.marker ?? null;

  useEffect(() => {
    if (conversationId == null || turnId == null || recordId == null) {
      setResolution({ status: "none" });
      return;
    }
    let cancelled = false;
    setResolution({ status: "loading" });
    aiApi.conversations
      .get(conversationId)
      .then(({ data }) => {
        if (cancelled) return;
        const turn = data.turns.find((t) => t.id === turnId);
        if (!turn) return setResolution({ status: "gone" });
        if (marker == null) return setResolution({ status: "none" });
        const citation = turn.citations.find((c) => c.marker === marker);
        if (!citation) return setResolution({ status: "missing" });
        // A citation into another Record does not belong on this page.
        if (citation.record_id !== recordId) return setResolution({ status: "elsewhere" });
        setResolution(
          hasCitationQuote(citation)
            ? { status: "passage", citation }
            : { status: "changed", page: citation.page },
        );
      })
      .catch(() => {
        // Someone else's Conversation reads exactly like a missing one.
        if (!cancelled) setResolution({ status: "gone" });
      });
    return () => { cancelled = true; };
  }, [conversationId, turnId, marker, recordId]);

  return resolution;
}
