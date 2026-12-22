import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { isAxiosError } from "axios";
import { activeRun, compactionRun, ProtocolMismatch, retryable, runtimeReader, type Depth, type ReaderConversation, type ReaderRun, type SelectionRequest } from "@/api/runtimeReader";
import type { ChatMessage } from "@/types/chat";
import { cn } from "@/lib/utils";
import { failureMessage, readFailureKind, type ReadFailureKind } from "@/lib/readFailure";
import { EmptyState } from "@/components/shared/EmptyState";
import { InterruptedState } from "@/components/shared/InterruptedState";
import { Skeleton } from "@/components/ui";
import { FOCUS_RING } from "@/components/ui/interaction";
import { PILL_SECONDARY } from "@/components/ui/pillStyles";
import { ChatInput } from "./ChatInput";
import { CHAT_COLUMN, CHAT_OPENING, CHAT_OPENING_COLUMN } from "./answerLayout";
import { ModelPill, type ModelPillOption } from "./ModelPill";
import { ChatMessageBubble } from "./ChatMessageBubble";
import { AskIrisMark } from "./AskIrisIcons";
import { ReasoningBar } from "./ReasoningBar";
import { StarterQuestions } from "./StarterQuestions";
import { EditQuestion } from "./EditQuestion";
import { ASK_STARTERS, PAPER_STARTERS } from "./askStarters";
import { TokenUsageMeter } from "./TokenUsageMeter";
import { AskedPassage, SELECTION_QUESTION, SELECTION_REFUSALS, SelectionChip, selectionRefusal, type AskSelection } from "./SelectionChip";
import { AskedImages, ATTACHMENT_REFUSALS, attachmentRefusal, AttachmentTray } from "../attachments/AttachedImages";
import { MAX_IMAGES, TOO_MANY, useAttachments } from "../attachments/useAttachments";
import { AskAboutContext, type AskAbout } from "../counts/askAbout";
import { RecordFiguresContext, useRecordFigures } from "../figures/recordFigures";
import { conversationTotals, toMessages, useCitedRecords } from "../runtime/messages";
import { trouble, type Trouble, type TroubleKind } from "../runtime/trouble";

/** `scroll-mt-4`, in pixels. */
const ANSWER_MARGIN = 16;

const DEPTHS: readonly ModelPillOption<Depth>[] = [
  { value: "ordinary", short: "Standard", label: "Standard", description: "A shorter search for a quicker answer", icon: "far fa-lightbulb" },
  { value: "deep", short: "Thorough", label: "Thorough research", description: "Searches and reads more before answering", icon: "fas fa-book-open-reader" },
];

const STATES: Record<ReaderRun["state"], string> = {
  queued: "Queued", running: "Research in progress", completed: "Answer ready", cancelled: "Stopped",
  conflict: "Conversation changed. Reconnect before asking again.", expired: "Research ran out of time",
  failed: "IRIS could not finish this question", deleted: "Conversation removed",
};
const TASKS = { pending: "Pending", in_progress: "In progress", done: "Done", blocked: "Blocked" };

export function ResearchProgress({ run }: { run: ReaderRun }) {
  return <section aria-label="Research progress" className="min-w-0 border-l-2 border-accent/30 pl-4 py-1 text-sm text-ink-quiet">
    <p role="status" aria-live="polite" className="font-medium text-ink">{STATES[run.state]}</p>
    {run.awaiting_reader && <p>Reconnect to continue research.</p>}
    {run.sources_available === false && <p>Some sources changed or are no longer readable.</p>}
    {run.plan && run.plan.steps.length > 0 && <>
      <ol aria-label="Research tasks" className="mt-3 space-y-2">
        {run.plan.steps.map(step => <li key={step.id} className="flex flex-wrap items-baseline gap-x-3 gap-y-1 break-words">
          <span className="min-w-0 flex-1 [overflow-wrap:anywhere]">{step.title}</span>
          <span className="text-xs text-ink-quiet">{TASKS[step.status]}</span>
        </li>)}
      </ol>
      <p className="mt-2 text-xs">Task status is the assistant’s assessment of its work.</p>
    </>}
    {run.compaction && run.compaction.compactions > 0 && <p className="mt-1 text-xs">
      Earlier conversation was condensed into a summary to make room. The original answers are kept, and a
      summary is never used as a source for exact details.</p>}
  </section>;
}


const ICON_ACTION = "inline-flex size-9 items-center justify-center rounded-full text-ink-quiet transition-colors hover:bg-selected/60 hover:text-ink focus-visible:outline-accent";

/** A compaction's status: the same words live, reconnected and reopened, and never an internal (IR-754). */
export function CompactionStatus({ run }: { run: ReaderRun }) {
  const done = run.state === "completed";
  const message = activeRun(run) ? "Compacting conversation"
    : done && run.compaction?.last === "kept" ? "Nothing older to condense yet"
    : done ? "Conversation compacted"
    : run.state === "cancelled" ? "Compaction stopped"
    : run.state === "conflict" ? "Conversation changed"
    : run.state === "deleted" ? "Conversation removed"
    : "Compaction unavailable";
  return <section aria-label="Conversation compaction" className="min-w-0 border-l-2 border-accent/30 pl-4 py-1 text-sm text-ink-quiet">
    <p role="status" aria-live="polite" className="font-medium text-ink">{message}</p>
    {activeRun(run) && run.awaiting_reader && <p>Reconnect to continue.</p>}
    {activeRun(run) && <p>The conversation stays as it is until this finishes. You can stop it.</p>}
    {done && run.compaction?.last === "compacted" && <p>
      Earlier answers were condensed into a summary to make room. Original answers are kept, and asking for an
      exact detail checks them, since a summary is never a source.</p>}
    {done && run.compaction?.last === "kept" && <p>Your conversation is unchanged.</p>}
    {(run.state === "failed" || run.state === "expired" || run.state === "cancelled") && <p>Your conversation is unchanged.</p>}
    {run.state === "conflict" && <p>Reconnect, then compact again.</p>}
  </section>;
}

interface Props {
  recordId?: number;
  conversationId?: string;
  /** A question handed over from elsewhere (IR-559): shown as a draft, never sent. */
  initialDraft?: string;
  /** The unsent draft as it changes, so a page can keep it across a close (IR-569). */
  onDraftChange?: (draft: string) => void;
  onConversation?: (id: string) => void;
  /** The narrow Paper Chat density. */
  dense?: boolean;
  /** The answer whose sources a page's panel shows, and how to pick one. */
  selectedId?: string | null;
  onSelectSources?: (message: ChatMessage) => void;
  /** The newest answer, each time one lands: a page shows its sources. */
  onAnswered?: (message: ChatMessage) => void;
  /** The Conversation's title as the server holds it, each time it is reopened (IR-1160). */
  onTitle?: (id: string, title: string) => void;
  /**
   * The problem the chat is showing, or undefined once it is gone (IR-1238). A page
   * uses it to say a failure the chat and its history list both met only once.
   */
  onProblem?: (kind: TroubleKind | undefined) => void;
  /** Paper Chat's this-paper / all-papers switch, shown beside the depth. */
  scopeToggle?: { allPapers: boolean; onChange: (allPapers: boolean) => void; locked?: boolean };
  /** A passage the reader chose to ask about (IR-581): sent with the next question, never on its own. */
  selection?: AskSelection | null;
  /** The reader removed the selection, or a question carrying it was admitted. */
  onSelectionChange?: (next: AskSelection | null) => void;
  /** Each time this changes to a number above zero the question box takes focus (IR-1234: New conversation). */
  focusRequest?: number;
  /** The composer's id, where the Ask IRIS tour points (IR-1342). */
  composerId?: string;
}

/** Both reader surfaces use the same persisted snapshot and transport (IR-730). */
export function RuntimeReader({ recordId, conversationId, initialDraft, onDraftChange, onConversation, dense = false,
  selectedId = null, onSelectSources, onAnswered, onTitle, onProblem, scopeToggle, selection = null, onSelectionChange, focusRequest = 0, composerId }: Props) {
  // The research scope: this paper, or every paper once the reader widens. Read on each request, so
  // widening continues the same conversation instead of starting another.
  const scope = scopeToggle?.allPapers ? undefined : recordId;
  const scopeNow = useRef(scope);
  scopeNow.current = scope;
  const api = useMemo(() => runtimeReader(() => scopeNow.current), []);
  const [conversation, setConversation] = useState<ReaderConversation>();
  const loadedConversationId = useRef<string | undefined>(undefined);
  const [run, setRun] = useState<ReaderRun>();
  const [depth, setDepth] = useState<Depth>("ordinary");
  const [draft, setDraft] = useState(initialDraft ?? "");
  const reportDraft = useRef(onDraftChange);
  reportDraft.current = onDraftChange;
  useEffect(() => { reportDraft.current?.(draft); }, [draft]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Trouble>();
  const generation = useRef(0);
  const pending = useRef<{ question: string; depth: Depth; key: string; conversation?: ReaderConversation;
    selection?: SelectionRequest; attachments: readonly string[] }>();
  const pendingRetry = useRef<{ key: string; run: ReaderRun }>();
  const sending = useRef(false);
  const composerRef = useRef<HTMLTextAreaElement>(null);
  useEffect(() => { if (focusRequest > 0) composerRef.current?.focus(); }, [focusRequest]);

  const fail = useCallback((failure: unknown) => setError(trouble(failure)), []);
  const reportProblem = useRef(onProblem);
  reportProblem.current = onProblem;
  const problemKind = error?.kind;
  useEffect(() => {
    reportProblem.current?.(problemKind);
    return () => reportProblem.current?.(undefined);
  }, [problemKind]);
  // Why the chosen passage was refused; the question stays editable and nothing else is blocked (IR-581).
  const [selectionNote, setSelectionNote] = useState<string>();
  const draftNow = useRef(draft);
  draftNow.current = draft;
  // A chart's question goes in unsent, over an earlier chart's but never over the reader's own words (IR-1441).
  const suggested = useRef("");
  const askAbout = useCallback<AskAbout>(question => {
    const free = !draftNow.current.trim() || draftNow.current === suggested.current;
    if (free) { suggested.current = question; setDraft(question); }
    composerRef.current?.focus();
    return free;
  }, []);
  // A question the reader already sent from the selection composer, waiting for the conversation (IR-581).
  const autoSend = useRef<string>();
  useEffect(() => {
    setSelectionNote(undefined);
    if (!selection) return;
    if (selection.send && selection.question) {
      autoSend.current = selection.question;
      return;
    }
    // An editable question, never sent until the reader presses Send.
    if (!draftNow.current.trim()) setDraft(selection.question || SELECTION_QUESTION);
    composerRef.current?.focus();
  }, [selection]);
  // Always sent with the question: the runtime finds the passage, or tells the model it could not (IR-581).
  const asked: SelectionRequest | undefined = selection
    ? { record_id: selection.recordId, manuscript_revision: selection.manuscriptRevision, page: selection.page,
        quote: selection.quote }
    : undefined;
  // The reader's own images, waiting to go with the next question (IR-1444).
  const { images, note: imageNote, setNote: setImageNote, add: addImages, remove: removeImage, clear: clearImages,
    restore: restoreImages, uploading } = useAttachments();
  const reportTitle = useRef(onTitle);
  reportTitle.current = onTitle;
  // Opening a conversation by its address: loading, then its content or one of the shared read states (IR-906).
  const [opening, setOpening] = useState<ReadFailureKind | "loading">();
  const [openAttempt, setOpenAttempt] = useState(0);
  const [openFailure, setOpenFailure] = useState<unknown>();
  const reopen = useCallback(async (id: string, version = generation.current) => {
    const next = await api.reopen(id);
    if (version !== generation.current) return;
    loadedConversationId.current = next.id;
    setConversation(next);
    setRun(next.runs[next.runs.length - 1]);
    setError(undefined);
    if (next.title) reportTitle.current?.(next.id, next.title);
    return next;
  }, [api]);

  useEffect(() => {
    // Sending a new question loads its saved conversation before the URL moves
    // from /ai to /ai/conversations/:id. Keep that loaded answer instead of
    // clearing it and reopening the same conversation a second time.
    if (conversationId && loadedConversationId.current === conversationId) {
      setOpening(undefined);
      setBusy(false);
      return;
    }
    const version = ++generation.current;
    loadedConversationId.current = undefined;
    setConversation(undefined); setRun(undefined); setError(undefined);
    pending.current = undefined; pendingRetry.current = undefined;
    clearImages(true);
    setOpening(conversationId ? "loading" : undefined);
    if (conversationId) {
      setBusy(true);
      void reopen(conversationId, version).then(() => {
        if (version === generation.current) setOpening(undefined);
      }, (failure) => {
        if (version !== generation.current) return;
        const status = isAxiosError(failure) ? failure.response?.status : undefined;
        // A lapsed session or an old page says so in the reader's own words; any other failure is a read state.
        if (failure instanceof ProtocolMismatch || status === 401 || status === 406) { setOpening(undefined); fail(failure); }
        else { setOpenFailure(failure); setOpening(readFailureKind(failure)); }
      }).finally(() => { if (version === generation.current) setBusy(false); });
    }
    const epoch = generation;
    return () => { ++epoch.current; };
    // A scope/address change detaches; it never asks the worker to cancel.
  }, [api, clearImages, conversationId, fail, reopen, openAttempt]);

  useEffect(() => {
    if (!run || !activeRun(run) || error) return;
    // Cancelled by this effect's own cleanup: moving to the new conversation's address must not stop the poll (IR-1379).
    let cancelled = false;
    const timer = setTimeout(() => {
      void api.status(run.id).then(async next => {
        if (cancelled) return;
        setRun(next);
        if (!activeRun(next)) await reopen(next.conversation_id);
      }).catch((failure) => { if (!cancelled) fail(failure); });
    }, 1000);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [api, run, error, fail, reopen]);

  /** `sentBefore`: the images of a question asked again or edited, sent instead of the waiting ones. */
  const send = async (question: string, retry = false, sentBefore?: readonly string[]): Promise<boolean> => {
    if (sending.current || (uploading && !sentBefore)) return false;
    const attachments = sentBefore ?? images.flatMap(image => image.id ?? []);
    const request = retry ? pending.current
      : { question, depth, key: crypto.randomUUID(), conversation, selection: asked, attachments };
    if (!request) return false;
    pending.current = request;
    sending.current = true;
    // A new question follows its progress at the bottom (IR-1391).
    pinned.current = true;
    // They leave the tray with the words, and come back with them if the question is refused.
    if (!retry && !sentBefore) clearImages();
    setBusy(true); setError(undefined);
    const version = generation.current;
    try {
      const next = await api.submit(request.question, request.depth, request.key, request.conversation,
        request.selection, request.attachments);
      if (version !== generation.current) return false;
      pending.current = undefined;
      if (request.selection) onSelectionChange?.(null);
      setRun(next);
      await reopen(next.conversation_id, version);
      if (version !== generation.current) return true;
      onConversation?.(next.conversation_id);
      return true;
    } catch (failure) {
      if (version !== generation.current) return false;
      const imageRefusal = request.attachments.length ? attachmentRefusal(failure) : null;
      if (imageRefusal) {
        pending.current = undefined;
        setDraft(request.question);
        restoreImages(request.attachments);
        setImageNote(ATTACHMENT_REFUSALS[imageRefusal]);
        return false;
      }
      const refusal = request.selection ? selectionRefusal(failure) : null;
      if (refusal) {
        pending.current = undefined;
        setDraft(request.question);
        restoreImages(request.attachments);
        setSelectionNote(SELECTION_REFUSALS[refusal]);
        return false;
      }
      if (isAxiosError(failure) && failure.response?.status === 409) {
        pending.current = undefined;
        setDraft(request.question);
        restoreImages(request.attachments);
        if (request.conversation) {
          try { await reopen(request.conversation.id, version); } catch (reopenFailure) { fail(reopenFailure); }
        }
        if (version === generation.current) {
          setError({ kind: "conflict", message: "This conversation changed. Reconnect, then send your question again.", retry: true });
        }
      } else {
        const next = trouble(failure);
        // Only a request that may still succeed is kept for Reconnect.
        if (!next.retry) pending.current = undefined;
        setError(next);
      }
      return false;
    }
    finally {
      sending.current = false;
      if (version === generation.current) setBusy(false);
    }
  };

  const sendNow = useRef(send);
  sendNow.current = send;
  useEffect(() => {
    const question = autoSend.current;
    if (!question || opening || busy || uploading || error || (run && activeRun(run))) return;
    // After the mount settles: a remount (React's development double mount, or a
    // conversation opening) restarts this reader and would orphan a request sent now.
    const timer = setTimeout(() => {
      if (autoSend.current !== question) return;
      autoSend.current = undefined;
      void sendNow.current(question);
    }, 0);
    return () => clearTimeout(timer);
  }, [selection, opening, busy, uploading, error, run]);

  /** The reader asks the same question again: a new run linked to this one, however many times it is clicked. */
  const retryRun = async (again = false) => {
    if (sending.current) return;
    const request = again ? pendingRetry.current : run && { key: crypto.randomUUID(), run };
    if (!request) return;
    pendingRetry.current = request;
    sending.current = true;
    setBusy(true); setError(undefined);
    const version = generation.current;
    try {
      const next = await api.retry(request.run.id, request.key);
      if (version !== generation.current) return;
      pendingRetry.current = undefined;
      setRun(next);
      await reopen(next.conversation_id, version);
    } catch (failure) {
      if (version !== generation.current) return;
      if (isAxiosError(failure) && failure.response?.status === 409) {
        // Another run is active, or the conversation moved on: show what is true now.
        pendingRetry.current = undefined;
        try { await reopen(request.run.conversation_id, version); } catch (reopenFailure) { fail(reopenFailure); }
        if (version === generation.current) {
          setError({ kind: "conflict", message: "This conversation changed. Reconnect, then ask your question again.", retry: true });
        }
      } else {
        const next = trouble(failure);
        if (!next.retry) pendingRetry.current = undefined;
        setError(next);
      }
    } finally {
      sending.current = false;
      if (version === generation.current) setBusy(false);
    }
  };

  // The box is disabled while a run is active, so focus follows once the stop has landed.
  const focusDraft = useRef(false);
  const stop = async () => {
    if (!run) return;
    const version = ++generation.current;
    setBusy(true);
    try {
      const next = await api.stop(run.id);
      if (version !== generation.current) return;
      setRun(next); setError(undefined);
      // A stopped question goes back in the box to edit and resend (IR-1236). Nothing is sent.
      if (next.state === "cancelled" && !compactionRun(next) && next.question) {
        // Never over text the reader has since typed.
        if (!draftNow.current.trim()) { setDraft(next.question); restoreImages(next.attachments); }
        focusDraft.current = true;
      }
      // A final answer can win the Stop race. Reopen that committed outcome.
      if (next.state === "completed") await reopen(next.conversation_id, version);
    } catch (failure) { if (version === generation.current) fail(failure); }
    finally { if (version === generation.current) setBusy(false); }
  };

  const reconnect = async () => {
    if (pending.current) { await send(pending.current.question, true); return; }
    if (pendingRetry.current) return retryRun(true);
    const id = run?.conversation_id ?? conversationId;
    if (!id) return;
    setBusy(true);
    try { await reopen(id); } catch (failure) { fail(failure); }
    finally { setBusy(false); }
  };

  // Only for the latest run, when it ended without an answer and the conversation is still as it asked.
  const canRetry = !!conversation && !!run && !error && !busy && retryable(run)
    && conversation.revision === run.base_revision
    && conversation.runs[conversation.runs.length - 1]?.id === run.id;

  const centered = !conversation?.runs.length && !run && !busy && !error && !opening;
  const records = useCitedRecords(conversation);
  const figures = useRecordFigures(conversation?.turns.flatMap(t => t.citations.map(c => c.record_id)) ?? []);
  const messages = useMemo(() => toMessages(conversation, run, records), [conversation, run, records]);
  const usage = useMemo(() => conversationTotals(conversation, run), [conversation, run]);
  const latestAnswer = [...messages].reverse().find(m => m.role === "assistant" && !m.endedRun);
  const answered = useRef(onAnswered);
  answered.current = onAnswered;
  const answeredKey = latestAnswer ? `${latestAnswer.id}:${latestAnswer.sources?.length ?? 0}` : "";
  useEffect(() => {
    if (latestAnswer) answered.current?.(latestAnswer);
    // Once per answer, and again when its paper cards arrive.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [answeredKey]);

  // A question edited in place (IR-1306): its earlier question and answer leave the page, and the
  // new one takes their place. The conversation keeps both; this browser remembers which it set aside.
  const [editingRun, setEditingRun] = useState<string | null>(null);
  const replacedKey = conversation ? `iris:replaced:${conversation.id}` : null;
  const [replaced, setReplaced] = useState<ReadonlySet<string>>(new Set());
  useEffect(() => {
    if (!replacedKey) { setReplaced(new Set()); return; }
    try { setReplaced(new Set(JSON.parse(localStorage.getItem(replacedKey) ?? "[]") as string[])); }
    catch { setReplaced(new Set()); }
  }, [replacedKey]);
  const setAside = (id: string, hidden: boolean) => setReplaced(current => {
    const next = new Set(current);
    if (hidden) next.add(id); else next.delete(id);
    if (replacedKey) try { localStorage.setItem(replacedKey, JSON.stringify([...next])); } catch { /* optional */ }
    return next;
  });
  const sendEdited = async (id: string, question: string, attachments: readonly string[]) => {
    setEditingRun(null);
    setAside(id, true);
    if (!(await send(question, false, attachments))) setAside(id, false);
  };

  const runs = [...(conversation?.runs ?? [])].filter(item => !replaced.has(item.id));
  if (run && !runs.some(item => item.id === run.id)) runs.push(run);
  // Only the latest question is edited in place, once its run has ended.
  const editable = runs.length > 0 && !activeRun(runs[runs.length - 1]) ? runs[runs.length - 1].id : null;

  // Follows the newest text while the reader is at the bottom; scrolling up lets go until they return.
  const scroller = useRef<HTMLDivElement>(null);
  const pinned = useRef(true);
  const followKey = `${messages.length}:${run?.state}:${run?.activity?.label}:${run?.activity?.step?.label}`;
  const column = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const box = scroller.current;
    if (box && pinned.current) box.scrollTop = box.scrollHeight;
  }, [followKey]);
  const latestRef = useRef<HTMLDivElement>(null);
  const working = useRef(false);
  working.current = !!run && activeRun(run);
  // Late growth -- source cards, math, a revised answer -- keeps the bottom in view too.
  useEffect(() => {
    const box = scroller.current;
    const inner = column.current;
    if (!box || !inner || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(() => {
      if (!pinned.current) return;
      const answer = latestRef.current;
      if (working.current || !answer) { box.scrollTop = box.scrollHeight; return; }
      // Never past the start of a finished answer: its figures load after it (IR-293).
      const start = box.scrollTop + answer.getBoundingClientRect().top - box.getBoundingClientRect().top - ANSWER_MARGIN;
      box.scrollTop = Math.max(box.scrollTop, Math.min(start, box.scrollHeight));
    });
    observer.observe(inner);
    return () => observer.disconnect();
  }, []);
  // A new answer, or an opened conversation, starts at the top of the latest answer (IR-1391).
  const latestId = latestAnswer?.id;
  useEffect(() => {
    const box = scroller.current;
    const answer = latestRef.current;
    if (!latestId || !box || !answer) return;
    answer.scrollIntoView?.({ block: "start" });
    // A long answer lets go of the bottom, so late growth does not pull the reader past it.
    pinned.current = box.scrollHeight - box.scrollTop - box.clientHeight < 80;
  }, [latestId]);

  const blocked = busy || !!error || !!opening || !!(run && activeRun(run));
  useEffect(() => {
    if (focusDraft.current && !blocked) { focusDraft.current = false; composerRef.current?.focus(); }
  }, [blocked]);

  return <div className={`flex h-full max-h-full min-h-0 min-w-0 flex-col bg-canvas ${centered ? CHAT_OPENING : "overflow-hidden"}`}>
    <div ref={scroller} onScroll={e => {
      const box = e.currentTarget;
      pinned.current = box.scrollHeight - box.scrollTop - box.clientHeight < 80;
    }} className={cn(
      // The opening takes the composer's own padding and width, so its edges line up with the box below (IR-1306).
      centered ? "px-4 py-6 sm:px-6" : dense ? "px-4 py-5" : "px-4 py-6 sm:px-6",
      centered ? "shrink-0 pb-1 text-center" : "flex-1 min-h-0 overflow-y-auto overflow-x-hidden scrollbar-thin")}>
      <div ref={column} className={cn(centered ? `${CHAT_OPENING_COLUMN} ${dense ? "space-y-5" : "space-y-6"}`
        : dense ? "space-y-5" : `${CHAT_COLUMN} space-y-6`)}>
        {centered && <div className={cn("flex flex-col items-center", dense ? "gap-2" : "gap-3")}>
          <span aria-hidden className={cn("inline-flex items-center justify-center rounded-full bg-selected/60 text-accent", dense ? "size-10" : "size-12")}>
            <AskIrisMark className={dense ? "size-5" : "size-6"} />
          </span>
          <p className={cn("font-display text-balance text-ink", dense ? "text-xl" : "text-display")}>
            {scope ? "Ask about this paper." : "What would you like to investigate?"}</p>
          <p className={cn("text-balance text-ink-quiet", dense ? "text-small" : "text-body")}>
            {scope ? "Answers come from this paper and cite the page they draw on."
              : "Ask about the research held in IRIS. Every answer cites the passages it draws on."}</p>
        </div>}
        {centered && <StarterQuestions questions={scope ? PAPER_STARTERS : ASK_STARTERS} onChoose={question => void send(question)} />}
        {opening === "loading" && <Skeleton rows={3} label="Loading this conversation…" onRetry={() => setOpenAttempt(n => n + 1)} />}
        {opening === "unavailable" && <div role="alert" className="py-10 text-center">
          <h2 className="font-display text-xl text-ink">This conversation is not available.</h2>
          <p className="mt-2 text-sm text-ink-quiet">It may have been deleted, or the link may be wrong.</p>
          <Link to="/ai" className={cn(PILL_SECONDARY, FOCUS_RING, "mt-5 inline-flex")}>Start a new conversation</Link>
        </div>}
        {opening === "failed" && <EmptyState icon="fa-plug-circle-xmark" tone="error" title="Could not load this conversation"
          message={failureMessage(openFailure)}
          action={<button type="button" onClick={() => setOpenAttempt(n => n + 1)} className={cn(PILL_SECONDARY, FOCUS_RING)}>Try again</button>} />}
        {opening === "interrupted" && <InterruptedState what="conversation" onRetry={() => setOpenAttempt(n => n + 1)} />}
        <AskAboutContext.Provider value={blocked ? null : askAbout}><RecordFiguresContext.Provider value={figures}>{runs.map(item => {
          const current = item.id === run?.id ? run : item;
          if (compactionRun(item)) return <CompactionStatus key={item.id} run={current} />;
          return <div key={item.id} className="space-y-5">
            {current.selection && <AskedPassage selection={current.selection} />}
            {!!current.attachments?.length && <AskedImages ids={current.attachments} />}
            {messages.filter(m => m.id === `q:${item.id}` || m.id === `a:${item.id}`).map(m => <div key={m.id} ref={m.id === latestId ? latestRef : undefined}
              className={m.id === latestId ? "scroll-mt-4" : undefined}>
              {m.role === "user" && editingRun === item.id
                ? <EditQuestion question={m.content} compact={dense} onCancel={() => setEditingRun(null)}
                  onSend={question => void sendEdited(item.id, question, current.attachments ?? [])} />
                : <ChatMessageBubble message={m} compact={dense} inlineSources
                  sourcesSelected={m.id === selectedId} onSelectSources={onSelectSources}
                  controlsDisabled={blocked}
                  onAskAgain={m.role === "user" ? question => void send(question, false, current.attachments ?? []) : undefined}
                  onEdit={m.role === "user" && item.id === editable ? () => setEditingRun(item.id) : undefined} />}
            </div>)}
            {(() => {
              // Only checked answers are shown: while the run works, the reader sees its progress (IR-1379).
              if (!activeRun(current)) return null;
              return <div className={cn("flex", dense ? "gap-2.5" : "gap-3")}>
                <div className={cn("rounded-full shrink-0 flex items-center justify-center bg-selected/60 text-accent", dense ? "w-7 h-7" : "w-8 h-8")}>
                  <AskIrisMark className={dense ? "w-4 h-4" : "w-[18px] h-[18px]"} />
                </div>
                <div className="min-w-0 flex-1">
                  <ReasoningBar compact={dense} activity={current.activity} plan={current.plan}
                    deep={current.depth === "deep"} runStartedAt={current.created_at} />
                  {current.awaiting_reader && <p className="mt-2 text-sm text-ink-quiet">Reconnect to continue research.</p>}
                </div>
              </div>;
            })()}
          </div>;
        })}</RecordFiguresContext.Provider></AskAboutContext.Provider>
        {busy && !run && !opening && <p role="status" className="text-sm text-ink-quiet">Connecting to Ask IRIS…</p>}
        {error && <div role="alert" className="space-y-2 text-sm text-ink">
          <p>{error.message}</p>
          {error.retry && <button type="button" disabled={busy} onClick={() => void reconnect()} className="min-h-11 underline text-accent">Reconnect</button>}
          {error.missing && <Link to="/ai" className="inline-flex min-h-11 items-center underline text-accent">Start a new conversation</Link>}
        </div>}
        {canRetry && run && <div className="flex justify-end gap-1">
          <button type="button" onClick={() => { setDraft(run.question); restoreImages(run.attachments); }} aria-label="Edit this question" title="Edit"
            className={ICON_ACTION}><i aria-hidden className="fas fa-pen text-small" /></button>
          <button type="button" onClick={() => void retryRun()} aria-label="Try this question again" title="Retry"
            className={ICON_ACTION}><i aria-hidden className="fas fa-rotate-right text-small" /></button>
        </div>}
        {run && activeRun(run) && compactionRun(run) && <button type="button" onClick={() => void stop()} disabled={busy}
          className="min-h-11 rounded-full border border-field px-5 text-sm text-ink focus-visible:outline-accent">
          Stop compaction</button>}
      </div>
    </div>
    <ChatInput id={composerId} centered={centered} textareaRef={composerRef} onSend={text => void send(text)} draft={draft} onDraftChange={setDraft}
      above={(selection || images.length > 0 || imageNote) && <div className="space-y-2">
        {selection && <SelectionChip selection={selection} onRemove={() => onSelectionChange?.(null)} note={selectionNote} />}
        <AttachmentTray images={images} note={imageNote} onRemove={removeImage} />
      </div>}
      onAttach={addImages} attachClosed={images.length >= MAX_IMAGES ? TOO_MANY : undefined} sendDisabled={uploading}
      beside={usage.latest && <TokenUsageMeter usage={usage.latest} />}
      onStop={run && activeRun(run) && !compactionRun(run) && !busy ? () => void stop() : undefined}
      maxLength={4000}
      placeholder={scope ? "Ask about this paper…" : "Ask about the research in IRIS…"}
      disabled={busy || !!error || !!opening || !!(run && activeRun(run))} label={scope ? "Ask about this paper" : "Ask about the research in IRIS"}>
      <ModelPill name="Research depth" value={depth} options={DEPTHS} onChange={setDepth}
        note="IRIS chooses the model for each answer." />
      {scopeToggle && <button type="button" onClick={() => scopeToggle.onChange(!scopeToggle.allPapers)}
        disabled={scopeToggle.locked}
        aria-pressed={scopeToggle.allPapers}
        aria-label={scopeToggle.allPapers ? "Searching all papers. Search only this paper" : "Searching this paper. Search all papers"}
        title={scopeToggle.locked ? "This chat started across all papers" : scopeToggle.allPapers ? "All papers" : "This paper"}
        className={cn("inline-flex h-8 items-center gap-1.5 rounded-full px-2.5 text-label font-medium transition-colors focus-visible:outline-accent",
          scopeToggle.allPapers ? "bg-action text-action-ink hover:bg-action-dark" : "text-ink-quiet hover:bg-selected/60")}>
        <i aria-hidden className={cn("text-label", scopeToggle.allPapers ? "fas fa-layer-group" : "far fa-file-lines")} />
        {scopeToggle.allPapers ? "All papers" : "This paper"}
      </button>}
    </ChatInput>
  </div>;
}
