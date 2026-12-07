import { useState, type FormEvent, type KeyboardEvent, type ReactNode, type Ref } from "react";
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
  /** The composer box's id, where a guided tour points at it (IR-1342). */
  id?: string;
}

const ATTACH_CLOSED = "Attaching files is not available yet";

export function ChatInput({ onSend, disabled, sendDisabled, children, beside, above, placeholder, label, draft, onDraftChange, maxLength, onStop, centered = false, textareaRef, id }: ChatInputProps) {
  const [ownText, setOwnText] = useState("");
  const text = draft ?? ownText;
  const setText = (next: string) => (onDraftChange ? onDraftChange(next) : setOwnText(next));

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
      className={`shrink-0 px-4 py-3 sm:px-6 ${centered ? "" : "border-t border-divider/80"}`}
    >
      {above && <div className={`mb-2 ${centered ? CHAT_OPENING_COLUMN : CHAT_COLUMN}`}>{above}</div>}
      <div id={id} className={`grid grid-cols-[minmax(0,1fr)_auto] gap-x-2 p-1.5 ${centered ? CHAT_OPENING_COLUMN : CHAT_COLUMN} ${CHAT_COMPOSER_SURFACE}`}>
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          rows={1}
          maxLength={maxLength}
          aria-label={label ?? placeholder ?? "Ask about the research in IRIS…"}
          placeholder={placeholder ?? "Ask about the research in IRIS…"}
          className={`col-span-2 min-h-9 min-w-0 bg-transparent px-2.5 py-1.5 text-body
            outline-none text-ink placeholder:text-ink-quiet disabled:opacity-50 ${CHAT_COMPOSER_FIELD}`}
        />
        <div className="col-start-1 row-start-2 flex min-w-0 flex-wrap items-center gap-1.5">
          {/* Visibly closed until uploads to a question exist. */}
          <button
            type="button"
            disabled
            title={ATTACH_CLOSED}
            aria-label={ATTACH_CLOSED}
            className={`${CHAT_COMPOSER_ICON} border border-divider text-disabled-ink cursor-not-allowed`}
          >
            <i className="fas fa-plus text-sm" aria-hidden />
          </button>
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
