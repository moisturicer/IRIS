import { useId, useRef, useState, type FormEvent } from "react";

import { unilinkApi } from "@/api/unilink";
import { Button } from "@/components/ui/Button";
import { FieldError } from "@/components/ui/FieldError";
import { FieldLabel } from "@/components/ui/FieldLabel";
import { fieldClasses, WARNING_NOTICE } from "@/components/ui/fieldClasses";
import { Input } from "@/components/ui/Input";
import { fieldError } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import type { SubmissionRow } from "@/types/unilink";

import { MAX_TEXT, MAX_TITLE } from "./words";

export interface Draft { title: string; text: string }

const count = new Intl.NumberFormat("en");

/** Paste an idea. The server decides what is too short; its sentence is shown under the box. */
export function IdeaForm({ initial, onSent }: { initial?: Draft; onSent: (submission: SubmissionRow) => void }) {
  const [title, setTitle] = useState(initial?.title ?? "");
  const [text, setText] = useState(initial?.text ?? "");
  const [textError, setTextError] = useState<string | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const box = useRef<HTMLTextAreaElement>(null);
  const id = useId();
  const over = text.length - MAX_TEXT;

  const refuse = (message: string) => {
    setTextError(message);
    box.current?.focus();
  };

  const send = async (event: FormEvent) => {
    event.preventDefault();
    if (sending) return;
    setFailure(null);
    if (!text.trim()) return refuse("Paste or write your idea first. Two sentences are enough to start.");
    if (over > 0) return refuse(`Your idea is ${count.format(over)} characters over the limit. Shorten it, then send it again.`);
    setTextError(null);
    setSending(true);
    try {
      const { data } = await unilinkApi.submit({ title: title.trim(), text });
      onSent(data);
    } catch (err) {
      setSending(false);
      const refused = fieldError(err, "text");
      if (refused) refuse(refused);
      else setFailure(fieldError(err, "title") ?? failureMessage(err, { lead: "Your idea wasn't sent. It's still here." }));
    }
  };

  return (
    <form onSubmit={(event) => void send(event)} noValidate aria-label="Your idea" className="space-y-4">
      <Input label="Title" id={`${id}-title`} optional value={title} maxLength={MAX_TITLE} size="lg" className="bg-surface"
        onChange={(event) => setTitle(event.target.value)} />
      <div>
        <FieldLabel htmlFor={`${id}-text`} label="What do you want to do, and how?" className="mb-1" />
        <textarea
          ref={box}
          id={`${id}-text`}
          rows={9}
          value={text}
          aria-required
          aria-invalid={textError ? true : undefined}
          aria-describedby={`${textError ? `${id}-error ` : ""}${id}-count`}
          placeholder="We want to forecast river floods a day ahead. We will validate the forecast against observed water levels."
          onChange={(event) => { setText(event.target.value); setTextError(null); }}
          className={`${fieldClasses(textError !== null)} bg-surface resize-y`}
        />
        <div className="flex flex-wrap items-start justify-between gap-x-4">
          <div className="min-w-0">{textError && <FieldError id={`${id}-error`}>{textError}</FieldError>}</div>
          <p id={`${id}-count`} className={`ml-auto mt-1 text-small tabular-nums ${over > 0 ? "font-semibold text-attention" : "text-ink-quiet"}`}>
            {count.format(text.length)} of {count.format(MAX_TEXT)} characters
          </p>
        </div>
      </div>
      <OutsideNotice what="your title and text" secrets />
      {failure && <p role="alert" className={WARNING_NOTICE}><i className="fas fa-circle-exclamation mt-1" aria-hidden />{failure}</p>}
      <Button type="submit" size="page" loading={sending}>{sending ? "Sending…" : "Find gaps and partners"}</Button>
    </form>
  );
}

/** Said before anything is sent (ADR-082 §6). */
export function OutsideNotice({ what, secrets = false }: { what: string; secrets?: boolean }) {
  return (
    <p className="flex items-start gap-2.5 text-small text-ink">
      <i className="fas fa-arrow-up-right-from-square mt-1 text-ink-quiet" aria-hidden />
      <span>
        <strong className="font-semibold">This sends {what} to an outside AI service.</strong>{" "}
        {secrets && "Leave out anything secret, such as an invention you haven't protected. "}
        In IRIS, only you can see the submission and its results.
      </span>
    </p>
  );
}
