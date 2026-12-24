import { cn } from "@/lib/utils";
import type { SubmissionState } from "@/types/unilink";

const STEPS: { state: SubmissionState; label: string }[] = [
  { state: "queued", label: "Waiting to start" },
  { state: "extracting", label: "Reading it and looking for gaps" },
  { state: "matching", label: "Looking for teams and papers" },
];

/** Where a running search is. Each change is announced. */
export function SubmissionProgress({ state }: { state: SubmissionState }) {
  const now = STEPS.findIndex((step) => step.state === state);
  return (
    <section aria-labelledby="unilink-progress">
      <h2 id="unilink-progress" className="font-display text-title font-semibold text-ink">Searching</h2>
      <p role="status" className="sr-only">{STEPS[now]?.label}</p>
      <ol className="mt-3 space-y-2">
        {STEPS.map((step, index) => (
          <li key={step.state} aria-current={index === now ? "step" : undefined}
            className={cn("flex items-start gap-2.5 text-body", index === now ? "font-semibold text-ink" : "text-ink-quiet")}>
            <i aria-hidden className={cn("mt-1 w-4 shrink-0 text-center text-small",
              index < now ? "fas fa-check" : index === now ? "fas fa-circle-notch animate-spin text-accent motion-reduce:animate-none" : "far fa-circle")} />
            <span>{step.label}{index < now && <span className="sr-only"> (finished)</span>}</span>
          </li>
        ))}
      </ol>
      <p className="mt-4 text-body text-ink-quiet">You can leave this page. The search keeps going, and you&apos;ll find it under Your submissions.</p>
    </section>
  );
}
