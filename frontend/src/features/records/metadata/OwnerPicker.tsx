/**
 * Add a paper's co-owners by name (IR-1386).
 *
 * Type part of a name; matching students show with their photo on the left,
 * their name and department; Enter or a click adds one as a tag, and the tag's
 * ✕ removes it. It is the ARIA 1.2 combobox pattern `AdviserCombobox` uses,
 * over Discover's people search (IR-697), so it finds exactly the people
 * Discover would show and never an address. Only students are offered; the
 * Adviser is never offered, and someone already added shows greyed out.
 *
 * `mode="many"` keeps a list of tags (Publish); `mode="one"` hands each choice
 * straight to `onPick` (RDCO's Add owner).
 */
import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";

import { peopleApi } from "@/api/people";
import { fieldClasses } from "@/components/ui/fieldClasses";
import { PersonAvatar } from "@/features/profile/PersonAvatar";
import { cn } from "@/lib/utils";
import type { PeopleSearchResult } from "@/types/people";

import { personName } from "./personName";

/** One chosen owner, as a tag shows them. */
export interface OwnerTag {
  id:         number;
  name:       string;
  photo_url?: string | null;
  /** Department, or whatever says who they are under the name. */
  detail?:    string;
}

/** How long typing must pause before the search runs. */
const SEARCH_DELAY_MS = 250;
/** How many matches the list shows. */
const MATCHES = 8;

const initials = (name: string) =>
  name.split(/\s+/).filter(Boolean).map((part) => part[0]).filter((c) => /\p{L}/u.test(c)).slice(0, 2).join("").toUpperCase() || "?";

export const tagOf = (person: PeopleSearchResult): OwnerTag => ({
  id: person.id,
  name: personName(person),
  photo_url: person.photo_url,
  detail: person.department_name || person.college_name || person.course_name || "",
});

interface OwnerPickerProps {
  id:           string;
  /** The search box's accessible name. */
  label:        string;
  mode:         "many" | "one";
  /** The tags shown (`many`); in `one`, just who is already an owner. */
  value:        OwnerTag[];
  onChange?:    (owners: OwnerTag[]) => void;
  onPick?:      (owner: OwnerTag) => void;
  /** Never offered: the paper's Adviser (IR-260). */
  adviserId?:   number | null;
  /** A tag without ✕: the person filling in the form must stay an owner. */
  lockedId?:    number | null;
  invalid?:     boolean;
  describedBy?: string;
  disabled?:    boolean;
}

export function OwnerPicker({
  id, label, mode, value, onChange, onPick, adviserId = null, lockedId = null,
  invalid = false, describedBy, disabled = false,
}: OwnerPickerProps) {
  const listId = useId();
  const optionId = (personId: number) => `${listId}-option-${personId}`;
  const inputRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState<number | null>(null);
  const [matches, setMatches] = useState<PeopleSearchResult[]>([]);
  const [state, setState] = useState<"idle" | "searching" | "done" | "failed">("idle");

  const added = new Set(value.map((tag) => tag.id));
  const options = matches.filter((person) => person.id !== adviserId);
  const choosable = options.filter((person) => !added.has(person.id));

  useEffect(() => {
    const needle = query.trim();
    if (needle.length < 2) {
      setMatches([]);
      setState("idle");
      return;
    }
    const controller = new AbortController();
    setState("searching");
    const timer = setTimeout(() => {
      peopleApi.search({ q: needle, role: "student", page_size: MATCHES })
        .then(({ data }) => {
          if (controller.signal.aborted) return;
          setMatches(data.results);
          setState("done");
        })
        .catch(() => {
          if (!controller.signal.aborted) setState("failed");
        });
    }, SEARCH_DELAY_MS);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [query]);

  const listShown = open && options.length > 0;

  function choose(person: PeopleSearchResult) {
    if (added.has(person.id) || person.id === adviserId) return;
    const tag = tagOf(person);
    if (mode === "many") onChange?.([...value, tag]);
    else onPick?.(tag);
    setQuery("");
    setActive(null);
    setOpen(false);
    inputRef.current?.focus();
  }

  function remove(tag: OwnerTag) {
    onChange?.(value.filter((t) => t.id !== tag.id));
    inputRef.current?.focus();
  }

  function move(step: 1 | -1) {
    if (choosable.length === 0) return;
    setOpen(true);
    const at = choosable.findIndex((p) => p.id === active);
    const next = at === -1 ? (step === 1 ? 0 : choosable.length - 1) : (at + step + choosable.length) % choosable.length;
    setActive(choosable[next].id);
  }

  function handleKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      move(1);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      move(-1);
    } else if (e.key === "Enter") {
      // Enter adds; it must never submit the form behind the list.
      e.preventDefault();
      const person = choosable.find((p) => p.id === active) ?? (choosable.length === 1 ? choosable[0] : undefined);
      if (person) choose(person);
    } else if (e.key === "Escape" && open) {
      // Close the list only; without this the same key closes the dialog too.
      e.preventDefault();
      e.stopPropagation();
      setOpen(false);
      setActive(null);
    }
  }

  const said =
    state === "failed" ? "The search didn't work. Try again."
      : state === "done" && options.length === 0 ? "No student matches that name."
        : null;

  return (
    <div className="space-y-2">
      {mode === "many" && value.length > 0 && (
        <ul aria-label="Owners" className="flex flex-wrap gap-2">
          {value.map((tag) => (
            <li key={tag.id} className="flex items-center gap-2 rounded-full border border-divider bg-surface py-1 pl-1 pr-2 text-small text-ink">
              <PersonAvatar photoUrl={tag.photo_url ?? null} initials={initials(tag.name)} size="sm" />
              <span className="break-words">{tag.name}{tag.id === lockedId && <span className="text-ink-quiet"> (you)</span>}</span>
              {tag.id !== lockedId && !disabled && (
                <button type="button" onClick={() => remove(tag)} aria-label={`Remove ${tag.name}`}
                  className="rounded-full px-1 text-ink-quiet hover:text-accent">
                  <span aria-hidden>✕</span>
                </button>
              )}
            </li>
          ))}
        </ul>
      )}

      <div className="relative">
        <input
          ref={inputRef}
          id={id}
          type="text"
          role="combobox"
          aria-label={label}
          autoComplete="off"
          aria-autocomplete="list"
          aria-expanded={listShown}
          aria-controls={listId}
          aria-activedescendant={listShown && active != null ? optionId(active) : undefined}
          aria-invalid={invalid || undefined}
          aria-describedby={describedBy}
          disabled={disabled}
          placeholder="Type a student's name"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setOpen(true);
            setActive(null);
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => {
            setOpen(false);
            setActive(null);
          }}
          onKeyDown={handleKeyDown}
          className={fieldClasses(invalid)}
        />

        {/* Rendered while closed too, so aria-controls always names something. */}
        <ul
          id={listId}
          role="listbox"
          aria-label="Students"
          hidden={!listShown}
          className="absolute z-10 mt-1 max-h-72 w-full overflow-y-auto rounded-control border border-divider bg-surface py-1 shadow-lg"
        >
          {options.map((person) => {
            const already = added.has(person.id);
            const tag = tagOf(person);
            return (
              <li
                key={person.id}
                id={optionId(person.id)}
                role="option"
                aria-selected={person.id === active}
                aria-disabled={already || undefined}
                // mousedown, not click: a click would blur the input first and close the list.
                onMouseDown={(e) => {
                  e.preventDefault();
                  choose(person);
                }}
                className={cn(
                  "flex items-center gap-3 px-3 py-2 text-body",
                  already ? "cursor-not-allowed opacity-50" : "cursor-pointer text-ink",
                  person.id === active && "bg-selected",
                )}
              >
                <PersonAvatar photoUrl={person.photo_url} initials={initials(tag.name)} size="sm" />
                <span className="min-w-0">
                  <span className="block break-words">{tag.name}</span>
                  <span className="block text-small text-ink-quiet">
                    {already ? "Already an owner" : tag.detail}
                  </span>
                </span>
              </li>
            );
          })}
        </ul>
        {open && said && (
          <p role="status" className="absolute z-10 mt-1 w-full rounded-control border border-divider bg-surface px-3 py-2 text-small text-ink-quiet shadow-lg">
            {said}
          </p>
        )}
      </div>
    </div>
  );
}
