import { useId } from "react";

import { CHECKBOX } from "@/components/ui/fieldClasses";
import { cn } from "@/lib/utils";

interface DiscoverableFieldProps {
  checked:  boolean;
  onChange: (checked: boolean) => void;
  /** The server's `visibility_consent`, shown word for word: ticking the box agrees to it. */
  consent:  string;
}

/** A Proposal owner's Discoverable choice (ADR-032 §8). Its text is the consent, apart from the Data Privacy Act's. */
export function DiscoverableField({ checked, onChange, consent }: DiscoverableFieldProps) {
  const id = useId();
  return (
    <div className="flex items-start gap-2.5">
      <input id={id} type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)}
        aria-describedby={`${id}-consent`} className={cn(CHECKBOX, "mt-1")} />
      <div className="min-w-0">
        <label htmlFor={id} className="text-body font-medium text-ink">Make this proposal Discoverable</label>
        <p id={`${id}-consent`} className="mt-1 text-small text-ink-quiet">{consent}</p>
      </div>
    </div>
  );
}
