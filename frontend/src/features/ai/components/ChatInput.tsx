import { useRef, useState, type ClipboardEvent, type DragEvent, type FormEvent, type KeyboardEvent, type ReactNode, type Ref } from "react";
import { FOCUS_RING } from "@/components/ui/interaction";
import { CHAT_COLUMN, CHAT_COMPOSER_FIELD, CHAT_COMPOSER_ICON, CHAT_COMPOSER_SURFACE, CHAT_OPENING_COLUMN } from "./answerLayout";
import { AskIrisNotice } from "./AskIrisNotice";

interface ChatInputProps {
  centered?: boolean;
  onSend:    (text: string) => void;
  disabled?: boolean;
  sendDisabled?: boolean;
  children?: ReactNode;
  /** Sits immediately left of Send (or Stop). */
  beside?: ReactNode;
  /** Above the box, in its column: what the question will carry, such as a selected passage (IR-581). */
  above?: ReactNode;
  placeholder?: string;
  /** The box's accessible name, when the placeholder is shortened for a narrow page. */
  label?: string;
  maxLength?: number;
  /**
   * The box's text, when the page keeps it: Ask IRIS keeps one unsent draft
   * per conversation (IR-562). Never sent on its own. Without it the box
   * keeps its own text.
   */
  draft?: string;
  onDraftChange?: (text: string) => void;
  /** While an answer is being written, the send button becomes this stop button. */
  onStop?: () => void;
  /** The text box, for a page to move focus into it (IR-1162). */
  textareaRef?: Ref<HTMLTextAreaElement>;
  /** Images the reader chose, pasted or dropped (IR-1444). Without it nothing can be attached. */
  onAttach?: (files: File[]) => void;
  /** Why no more can be attached, such as ten already waiting. */
  attachClosed?: string;
  /** The composer box's id, where a guided tour points at it (IR-1342). */
  id?: string;
}

const holdsFiles = (e: DragEvent) => Array.from(e.dataTransfer?.types ?? []).includes("Files");

export function ChatInput({ onSend, disabled, sendDisabled, children, beside, above, placeholder, label, draft, onDraftChange, maxLength, onStop, centered = false, textareaRef, id, onAttach, attachClosed }: ChatInputProps) {
  const [ownText, setOwnText] = useState("");
  const text = draft ?? ownText;
  const setText = (next: string) => (onDraftChange ? onDraftChange(next) : setOwnText(next));

  const picker = useRef<HTMLInputElement>(null);
  const [dropping, setDropping] = useState(false);
  const attach = disabled ? undefined : onAttach;

  const handlePaste = (e: ClipboardEvent<HTMLTextAreaElement>) => {
    const files = Array.from(e.clipboardData?.files ?? []);
    // Text copied from a document also carries a picture of itself: the words win.
    if (!attach || !files.length || e.clipboardData.getData("text/plain")) return;
    e.preventDefault();
    attach(files);
  };

  const handleDrop = (e: DragEvent) => {
    if (!onAttach || !holdsFiles(e)) return;
    // Handled even while the box is closed, so the browser never opens the file over the page.
    e.preventDefault();
    setDropping(false);
    attach?.(Array.from(e.dataTransfer.files));
  };

  const submit = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled || sendDisabled) return;
    onSend(trimmed);
    setText("");
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    submit();
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      onDragOver={onAttach && ((e) => { if (holdsFiles(e)) { e.preventDefault(); setDropping(!disabled); } })}
      onDragLeave={onAttach && ((e) => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setDropping(false); })}
      onDrop={onAttach && handleDrop}
      className={`shrink-0 px-4 py-3 sm:px-6 ${centered ? "" : "border-t border-divider/80"}`}
    >
      {above && <div className={`mb-2 ${centered ? CHAT_OPENING_COLUMN : CHAT_COLUMN}`}>{above}</div>}
      <div id={id} className={`grid grid-cols-[minmax(0,1fr)_auto] gap-x-2 p-1.5 ${centered ? CHAT_OPENING_COLUMN : CHAT_COLUMN} ${CHAT_COMPOSER_SURFACE} ${dropping ? "border-accent ring-2 ring-focus/20" : ""}`}>
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          onPaste={handlePaste}
          disabled={disabled}
          rows={1}
          maxLength={maxLength}
          aria-label={label ?? placeholder ?? "Ask about the research in IRIS…"}
          placeholder={placeholder ?? "Ask about the research in IRIS…"}
          className={`col-span-2 min-h-9 min-w-0 bg-transparent px-2.5 py-1.5 text-body
            outline-none text-ink placeholder:text-ink-quiet disabled:opacity-50 ${CHAT_COMPOSER_FIELD}`}
        />
        <div className="col-start-1 row-start-2 flex min-w-0 flex-wrap items-center gap-1.5">
          {onAttach && <>
            <input ref={picker} type="file" multiple hidden accept="image/jpeg,image/png" aria-label="Choose images"
              onChange={(e) => {
                const files = Array.from(e.target.files ?? []);
                // So the same file can be chosen again after it is removed.
                e.target.value = "";
                if (files.length) attach?.(files);
              }} />
            <button
              type="button"
              onClick={() => picker.current?.click()}
              disabled={disabled || !!attachClosed}
              title={attachClosed ?? "Attach images"}
              aria-label={attachClosed ?? "Attach images"}
              className={`${CHAT_COMPOSER_ICON} border border-divider text-ink-quiet transition-colors
                hover:bg-selected/60 hover:text-ink disabled:text-disabled-ink disabled:hover:bg-transparent
                disabled:cursor-not-allowed ${FOCUS_RING}`}
            >
              <i className="fas fa-plus text-sm" aria-hidden />
            </button>
          </>}
          {children}
        </div>
        <div className="col-start-2 row-start-2 self-start flex items-center gap-1">
        {beside}
        {onStop ? <button
          type="button"
          onClick={onStop}
          className={`${CHAT_COMPOSER_ICON} bg-action text-action-ink
            hover:bg-action-hover active:scale-95 motion-reduce:active:scale-100
            transition-[background-color,transform] duration-150 motion-reduce:transition-none ${FOCUS_RING}`}
          aria-label="Stop research"
          title="Stop"
        >
          <span aria-hidden className="size-3 rounded-none bg-current" />
        </button> : <button
          type="submit"
          disabled={disabled || sendDisabled || !text.trim()}
          className={`${CHAT_COMPOSER_ICON} bg-action text-action-ink
            hover:bg-action-hover disabled:bg-selected/60 disabled:text-ink-quiet disabled:cursor-not-allowed
            active:scale-95 disabled:active:scale-100 motion-reduce:active:scale-100
            transition-[background-color,color,transform] duration-150 motion-reduce:transition-none ${FOCUS_RING}`}
          aria-label="Send message"
        >
          <i className="fas fa-arrow-up text-sm" aria-hidden />
        </button>}
        </div>
      </div>
      <AskIrisNotice className={`text-center mt-1.5 ${CHAT_COLUMN}`} />
    </form>
  );
}
