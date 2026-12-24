import { useId, useRef, useState } from "react";

import { Button } from "@/components/ui/Button";
import { FieldLabel } from "@/components/ui/FieldLabel";
import { fieldClasses } from "@/components/ui/fieldClasses";
import { Modal } from "@/components/ui/Modal";
import type { Match, Submission } from "@/types/unilink";

import { offered, wanted } from "./sources";
import { listed, submissionName, withoutArticle } from "./words";

/** A first message. It quotes the team's own words, and says nothing about what they lack (ADR-082 §8). */
export function firstMessage(submission: Submission, match: Match): string {
  const texts = (pairs: ReturnType<typeof offered>, from: { id: number; text: string }[] | null) =>
    [...new Set(pairs.map((pair) => from?.find((item) => item.id === pair.item)?.text).filter((text): text is string => Boolean(text)))];
  const have = offered(match);
  const needs = texts(have, submission.gaps);
  const gives = texts(wanted(match), submission.offers).map(withoutArticle);
  return [
    "Hello,",
    [`I read your open proposal "${match.proposal.title}" in IRIS.`, have[0] && `This part stood out: "${have[0].their_quote}"`].filter(Boolean).join(" "),
    [
      `We are working on "${submissionName(submission)}"${needs.length ? ` and are looking for ${listed(needs)}` : ""}.`,
      gives.length > 0 && `We have ${listed(gives)}, which may be useful to you.`,
    ].filter(Boolean).join(" "),
    "Could we talk about whether we can help each other?",
  ].join("\n\n");
}

export function WriteDialog({ submission, match, onClose }: { submission: Submission; match: Match; onClose: () => void }) {
  const [message, setMessage] = useState(() => firstMessage(submission, match));
  const [copied, setCopied] = useState<"no" | "yes" | "failed">("no");
  const box = useRef<HTMLTextAreaElement>(null);
  const id = useId();

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(message);
      setCopied("yes");
    } catch {
      box.current?.select();
      setCopied("failed");
    }
  };

  return (
    <Modal open sheet onClose={onClose} title="Write to this team" describedBy={`${id}-how`}
      footer={(
        <div className="flex flex-wrap items-center justify-end gap-3">
          <p role="status" className="mr-auto text-small text-ink-quiet">
            {copied === "yes" ? "Copied." : copied === "failed" ? "It couldn't be copied. Press Ctrl+C, or Cmd+C on a Mac." : ""}
          </p>
          <Button type="button" size="page" onClick={() => void copy()}><i className="fas fa-copy" aria-hidden />Copy message</Button>
        </div>
      )}>
      <div className="space-y-3">
        <p id={`${id}-how`} className="text-body text-ink-quiet">
          IRIS doesn&apos;t send this. Copy it, then send it to {listed(match.proposal.authors ?? []) || "the team"} yourself.
        </p>
        <div>
          <FieldLabel htmlFor={`${id}-message`} label="Your message" className="mb-1" />
          <textarea ref={box} id={`${id}-message`} rows={12} value={message} onChange={(event) => { setMessage(event.target.value); setCopied("no"); }}
            className={`${fieldClasses(false)} resize-y bg-surface text-base sm:text-control`} />
        </div>
      </div>
    </Modal>
  );
}
