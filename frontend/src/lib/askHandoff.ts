/**
 * Handing a question to Ask IRIS as a draft (IR-559). It travels in router state, not the URL, so it isn't
 * kept in shared or bookmarked history, and nothing is sent until the reader presses Send.
 */
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { useCallback, useEffect, useState } from "react";

export const ASK_PATH = "/ai";

/**
 * A Conversation's own address (IR-548). Owning it grants nothing: the API
 * decides who may read it, and someone else's reads as missing.
 */
export function conversationPath(id: number): string {
  return `${ASK_PATH}/conversations/${id}`;
}

interface HandoffState {
  draft?: unknown;
}

export function askHandoffState(question: string): HandoffState {
  return { draft: question };
}

export function useAskIrisHandoff() {
  const navigate = useNavigate();
  return useCallback(
    (question: string) => navigate(ASK_PATH, { state: askHandoffState(question) }),
    [navigate],
  );
}

/**
 * Read once on arrival, from router state or a legacy `?q=` link, then stripped so a reload or a shared
 * link cannot replay it.
 */
export function useConsumeHandoff(): string | null {
  const location = useLocation();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [draft] = useState<string | null>(() => {
    const fromState = (location.state as HandoffState | null)?.draft;
    const legacy = searchParams.get("q");
    const text = typeof fromState === "string" ? fromState : legacy;
    return text && text.trim() ? text : null;
  });

  useEffect(() => {
    if (location.state == null && !searchParams.has("q")) return;
    const next = new URLSearchParams(searchParams);
    next.delete("q");
    const search = next.toString();
    navigate(
      { pathname: location.pathname, search: search ? `?${search}` : "" },
      { replace: true, state: null },
    );
    // Runs once, on arrival: the draft is already captured above.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return draft;
}
