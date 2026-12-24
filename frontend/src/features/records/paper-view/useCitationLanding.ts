import { useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";

import { conversationPath } from "@/lib/askHandoff";
import {
  answerReference,
  citedPage,
  landedAsPageContext,
  trustedCitation,
  type AnswerReturn,
} from "@/lib/citedPage";
import { useCitationReference, type CitationResolution } from "./useCitationReference";

export interface CitationLanding {
  /** Where re-reading the answer reference stands (`none` when there is none). */
  resolution: CitationResolution;
  /** The page a citation or `?page=` asks for, null for none. */
  openAtPage: number | null;
  /** `openAtPage`, held back while the reference is still being re-read. */
  landingPage: number | null;
  /** Back to the answer this landing came from; undefined when there is none to go back to. */
  backToAnswer: (() => void) | undefined;
  /** The answer Paper Chat should reopen at, bumped on each Back to answer. */
  chatReturn: AnswerReturn | null;
  /** The passage to draw: the one this load carried, else the one re-read. */
  navCitation: ReturnType<typeof trustedCitation> | Extract<CitationResolution, { status: "passage" }>["citation"] | null;
  /** The Overview cited a page as a whole, so only that page is marked. */
  pageContext: boolean;
}

/**
 * Landing on Paper View from a citation (IR-1269): which page to open at, the passage to draw, and the way back
 * to the answer. `openPaperChat` opens this page's Paper Chat panel.
 */
export function useCitationLanding(id: string | undefined, openPaperChat: () => void): CitationLanding {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const location = useLocation();

  // A citation links here with `?page=` (IR-284); `lib/citedPage` reads it. One this load carried is used as is,
  // any other (a reload, a restored tab) is re-resolved through the reader's own Conversation, whose page wins (IR-578).
  const reference = answerReference(searchParams);
  const carried = trustedCitation(location.state, reference);
  const resolution = useCitationReference(carried ? null : reference, id ? Number(id) : null);
  const resolvedPage =
    resolution.status === "passage" ? resolution.citation.page
      : resolution.status === "changed" ? resolution.page
        : null;
  const openAtPage = resolvedPage ?? citedPage(searchParams.get("page"));
  // The reader lands once per navigation, so it waits for the re-read: a
  // landing on the address's page would not move again to the page it reads now.
  const landingPage = resolution.status === "loading" ? null : openAtPage;
  // Back to answer (IR-578): Ask IRIS's lives at its address; Paper Chat's is
  // this page's panel, opened on that conversation.
  const [chatReturn, setChatReturn] = useState<AnswerReturn | null>(null);
  const backToAnswer =
    reference && resolution.status !== "gone" && resolution.status !== "loading"
      ? () => {
          if (reference.from === "ask") {
            navigate(`${conversationPath(reference.conversationId)}?turn=${reference.turnId}`);
            return;
          }
          openPaperChat();
          setChatReturn((last) => ({
            conversationId: reference.conversationId,
            turnId: reference.turnId,
            key: (last?.key ?? 0) + 1,
          }));
        }
      : undefined;

  // A citation carries its chunk as router `state` (IR-335). A typed URL or refresh carries none, and the reader
  // still opens at `openAtPage` with nothing to highlight.
  const navCitation = carried ?? (resolution.status === "passage" ? resolution.citation : null);
  // The Overview cites a page as a whole: only that page is marked (IR-578).
  const pageContext = landedAsPageContext(searchParams, location.state);

  return { resolution, openAtPage, landingPage, backToAnswer, chatReturn, navCitation, pageContext };
}
