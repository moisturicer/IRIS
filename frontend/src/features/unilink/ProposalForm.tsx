import { useId, useRef, useState, type FormEvent } from "react";

import { unilinkApi } from "@/api/unilink";
import { UploadDropzone } from "@/components/shared/UploadDropzone";
import { Button } from "@/components/ui/Button";
import { FieldError } from "@/components/ui/FieldError";
import { WARNING_NOTICE } from "@/components/ui/fieldClasses";
import { COLOUR_TRANSITION } from "@/components/ui/interaction";
import { fieldError } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import { cn } from "@/lib/utils";
import type { SubmissionRow } from "@/types/unilink";

import { HaveAndNeed, ProposalFields } from "./ProposalFields";
import { readSheet, SheetError, SHEET_PROBLEM } from "./sheet";
import { asSent, EMPTY_DRAFT, MAX_TEXT, readLength, type Draft } from "./words";

type Way = "upload" | "type";
const WAYS: { way: Way; icon: string; label: string }[] = [
  { way: "upload", icon: "fa-file-arrow-up", label: "Upload a PDF" },
  { way: "type", icon: "fa-pen", label: "Type it" },
];
const HEADING = "font-display text-title font-semibold text-ink";
const count = new Intl.NumberFormat("en");

/** Two ways to add a proposal. Changing the way never clears what was typed. */
export function ProposalForm({ initial, onSent }: { initial?: Draft; onSent: (submission: SubmissionRow) => void }) {
  const [way, setWay] = useState<Way>(initial ? "type" : "upload");
  const [draft, setDraft] = useState<Draft>({ ...EMPTY_DRAFT, ...initial });
  const [file, setFile] = useState<string | null>(null);
  const [reading, setReading] = useState<string | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [textError, setTextError] = useState<string | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const textBox = useRef<HTMLTextAreaElement>(null);
  const titleBox = useRef<HTMLInputElement>(null);
  const drop = useRef<HTMLDivElement>(null);
  const id = useId();

  const change = (part: Partial<Draft>) => {
    setDraft((now) => ({ ...now, ...part }));
    setTextError(null);
  };
  const refuse = (message: string) => {
    setTextError(message);
    textBox.current?.focus();
  };

  const take = async ([chosenFile]: File[]) => {
    if (!chosenFile || reading) return;
    setFileError(null);
    setReading(chosenFile.name);
    try {
      const sheet = await readSheet(chosenFile);
      // A first sheet leaves what was typed where it has nothing; another sheet replaces the last one's.
      const filled = file ? sheet : Object.fromEntries(Object.entries(sheet).filter(([, value]) => value));
      change(filled);
      setFile(chosenFile.name);
      window.setTimeout(() => titleBox.current?.focus());
    } catch (error) {
      setFileError(error instanceof SheetError ? error.message : SHEET_PROBLEM.unreadable);
    }
    setReading(null);
  };

  const send = async (event: FormEvent) => {
    event.preventDefault();
    if (sending || reading) return;
    setFailure(null);
    if (way === "upload" && !file) {
      setFileError("Choose your proposal sheet first.");
      return drop.current?.querySelector<HTMLElement>("[role=button]")?.focus();
    } else {
      const over = readLength(draft) - MAX_TEXT;
      if (!draft.text.trim()) return refuse("Add a description first. Two sentences are enough to start.");
      if (over > 0) return refuse(`This is ${count.format(over)} characters over the limit. Shorten it, then try again.`);
    }
    setSending(true);
    try {
      const { data } = await unilinkApi.submit(asSent(draft));
      onSent(data);
    } catch (error) {
      setSending(false);
      const refused = fieldError(error, "text");
      if (refused) refuse(refused);
      else setFailure(fieldError(error, "title", "keywords", "have", "need", "proponents", "adviser")
        ?? failureMessage(error, { lead: "The search didn't start. What you wrote is still here." }));
    }
  };

  const filling = way === "type" || (way === "upload" && file !== null);
  return (
    <form onSubmit={(event) => void send(event)} noValidate aria-label="Your proposal" className="min-w-0">
      <fieldset>
        <legend className="sr-only">How do you want to add your proposal?</legend>
        <div className="grid grid-cols-2 gap-0.5 rounded-control bg-selected p-0.5 sm:inline-grid">
          {WAYS.map((one) => (
            <label key={one.way} className={cn(
              "relative flex min-h-11 cursor-pointer flex-col items-center justify-center gap-x-2 gap-y-1 rounded-control px-2 py-2 text-center text-small font-semibold sm:flex-row sm:px-5",
              "has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-focus has-[:focus-visible]:ring-offset-2", COLOUR_TRANSITION,
              way === one.way ? "bg-surface text-ink ring-1 ring-field" : "text-ink-quiet hover:text-ink")}>
              <input type="radio" name={`${id}-way`} value={one.way} checked={way === one.way}
                onChange={() => { setWay(one.way); setFailure(null); }}
                className="absolute inset-0 m-0 cursor-pointer appearance-none focus:outline-none" />
              <i className={`fas ${one.icon} text-small`} aria-hidden />{one.label}
            </label>
          ))}
        </div>
      </fieldset>

      <div className="mt-6 space-y-section-lg">
        {way === "upload" && !file && (
          <div ref={drop}>
            <UploadDropzone onFiles={(files) => void take(files)} accept=".pdf,application/pdf" disabled={reading !== null}
              label="Your proposal sheet:"
              hint="PDF, up to 20 MB. IRIS fills in the form from it, and you check it before anything is sent." />
            {fileError && <div role="alert"><FieldError>{fileError}</FieldError></div>}
          </div>
        )}
        <p role="status" className={reading ? "text-small text-ink-quiet" : "sr-only"}>
          {reading ? `Reading ${reading}…` : file && way === "upload" ? `${file} was read. The form below is filled in.` : ""}
        </p>

        {filling && (
          <section aria-labelledby={`${id}-proposal`}>
            <h2 id={`${id}-proposal`} className={HEADING}>Your proposal</h2>
            {way === "upload" && (
              <div className="mt-3">
                <div className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-card border border-divider bg-surface py-2 pl-4 pr-2">
                  <i className="fas fa-file-pdf text-accent" aria-hidden />
                  <p className="min-w-0 flex-1 basis-48">
                    <span className="block break-words text-body font-semibold text-ink">{file}</span>
                    <span className="block text-small text-ink-quiet">Filled in below. Check it against your sheet.</span>
                  </p>
                  <UploadDropzone compact onFiles={(files) => void take(files)} accept=".pdf,application/pdf" label="another sheet" disabled={reading !== null} />
                </div>
                {fileError && <div role="alert"><FieldError>{fileError}</FieldError></div>}
              </div>
            )}
            <ProposalFields id={id} draft={draft} onChange={change} textError={textError} textRef={textBox} titleRef={titleBox} />
          </section>
        )}

        <HaveAndNeed id={id} draft={draft} onChange={change} />

        <div className="border-t border-divider pt-5">
          <OutsideNotice />
          {failure && <p role="alert" className={`mt-4 ${WARNING_NOTICE}`}><i className="fas fa-circle-exclamation mt-1" aria-hidden />{failure}</p>}
          <Button type="submit" size="page" loading={sending} className="mt-4 w-full sm:w-auto">{sending ? "Starting…" : "Find teams"}</Button>
        </div>
      </div>
    </form>
  );
}

/** Said before anything is sent (ADR-082 §6). */
function OutsideNotice() {
  return (
    <p className="flex max-w-prose items-start gap-2.5 text-small text-ink">
      <i className="fas fa-arrow-up-right-from-square mt-1 text-ink-quiet" aria-hidden />
      <span>
        <strong className="font-semibold">
          This sends your title, description, keywords, and what you offer and need to an outside AI service.
        </strong>{" "}
        The proponents&apos; and adviser&apos;s names stay in IRIS. Leave out anything secret, such as an invention you haven&apos;t
        protected. Only you can see this page. Other teams can find only proposals submitted in IRIS.
      </span>
    </p>
  );
}
