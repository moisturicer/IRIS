import { useState, type RefObject } from "react";

import { FieldError } from "@/components/ui/FieldError";
import { FieldLabel } from "@/components/ui/FieldLabel";
import { fieldClasses } from "@/components/ui/fieldClasses";
import { Input } from "@/components/ui/Input";
import { FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";

import { MAX_TEXT, MAX_TITLE, readLength, type Draft } from "./words";

const count = new Intl.NumberFormat("en");
/** The count shows only once the limit is near. */
const NEAR = 8_000;

interface FieldsProps {
  /** Starts every field's id. */
  id: string;
  draft: Draft;
  onChange: (part: Partial<Draft>) => void;
}

/** What a proposal sheet holds. */
export function ProposalFields({ id, draft, onChange, textError, textRef, titleRef }: FieldsProps & {
  textError: string | null;
  textRef: RefObject<HTMLTextAreaElement>;
  titleRef: RefObject<HTMLInputElement>;
}) {
  const length = readLength(draft);
  return (
    <div className="mt-4 space-y-4">
      <Input ref={titleRef} label="Title of the research project" id={`${id}-title`} optional size="lg" className="bg-surface"
        value={draft.title} maxLength={MAX_TITLE} onChange={(event) => onChange({ title: event.target.value })} />
      <div>
        <FieldLabel htmlFor={`${id}-text`} label="Abstract or brief description" className="mb-1" />
        <textarea
          ref={textRef}
          id={`${id}-text`}
          rows={8}
          value={draft.text}
          aria-required
          aria-invalid={textError ? true : undefined}
          aria-describedby={[textError && `${id}-error`, length > NEAR && `${id}-count`].filter(Boolean).join(" ") || undefined}
          onChange={(event) => onChange({ text: event.target.value })}
          className={`${fieldClasses(textError !== null)} resize-y bg-surface text-base sm:text-control`}
        />
        {textError && <FieldError id={`${id}-error`}>{textError}</FieldError>}
        {length > NEAR && (
          <p id={`${id}-count`} className={`mt-1 text-small tabular-nums ${length > MAX_TEXT ? "font-semibold text-attention" : "text-ink-quiet"}`}>
            {count.format(length)} of {count.format(MAX_TEXT)} characters, with what you offer and need
          </p>
        )}
      </div>
      <Input label="Keywords" id={`${id}-keywords`} optional size="lg" className="bg-surface" value={draft.keywords} maxLength={500}
        onChange={(event) => onChange({ keywords: event.target.value })} />
      <div className="grid gap-4 sm:grid-cols-[3fr_2fr]">
        <Input label="Proponents" id={`${id}-proponents`} optional size="lg" className="bg-surface" value={draft.proponents} maxLength={1000}
          hint="Separate the names with commas." onChange={(event) => onChange({ proponents: event.target.value })} />
        <Input label="Adviser" id={`${id}-adviser`} optional size="lg" className="bg-surface" value={draft.adviser} maxLength={250}
          onChange={(event) => onChange({ adviser: event.target.value })} />
      </div>
    </div>
  );
}

const QUESTIONS = [
  { name: "have", label: "What you can offer", example: "Hourly rainfall records from twelve gauges" },
  { name: "need", label: "What you need", example: "Observed river water levels" },
] as const;

/** Optional, and folded away: a sheet has no place for either. */
export function HaveAndNeed({ id, draft, onChange }: FieldsProps) {
  const [open, setOpen] = useState(Boolean(draft.have || draft.need));
  const shown = open || Boolean(draft.have || draft.need);
  return (
    <div className="border-t border-divider pt-5">
      {!shown ? (
        <button type="button" onClick={() => setOpen(true)} aria-expanded={false}
          className={cn("inline-flex min-h-11 items-center gap-2 rounded-control text-control font-semibold text-accent hover:underline", FOCUS_RING)}>
          <i className="fas fa-plus text-small" aria-hidden />Add what you can offer or need
        </button>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {QUESTIONS.map(({ name, label, example }) => (
            <div key={name}>
              <FieldLabel htmlFor={`${id}-${name}`} label={label} optional className="mb-1" />
              <textarea id={`${id}-${name}`} rows={3} value={draft[name]} placeholder={example}
                onChange={(event) => onChange({ [name]: event.target.value })}
                className={`${fieldClasses(false)} resize-y bg-surface text-base sm:text-control`} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
