/**
 * A record's metadata fields (IR-408; spec §4.4 step 2, §4.12).
 *
 * The one place a record's title, abstract, adviser, authors and hints are
 * edited. Publish's Details step renders it now; Paper View's *Edit details*
 * dialog will render the same component (F5), so the two cannot drift.
 *
 * It renders fields only, inside the caller's `react-hook-form` provider: the
 * caller owns saving, and so decides what "Continue" or "Save" means.
 *
 * Less-common fields sit behind **More details**, closed by default, so the
 * step stays short. Validation errors are linked to their fields with
 * `aria-describedby` and carry a glyph, not only a colour.
 */
import { useState, type ReactNode } from "react";
import { INSTITUTION } from "@/config/institution";
import { choosableAreas } from "@/lib/areas";
import { Controller, useFormContext, type FieldErrors } from "react-hook-form";

import { FieldError } from "@/components/ui/FieldError";
import { FieldLabel } from "@/components/ui/FieldLabel";
import { Select } from "@/components/ui/Select";
import { CHECKBOX, LABEL, LOAD_ERROR, fieldClasses } from "@/components/ui/fieldClasses";
import { FOCUS_RING } from "@/components/ui/interaction";
import { PILL_SECONDARY } from "@/components/ui/pillStyles";
import { cn } from "@/lib/utils";
import type { AdviserOption } from "@/types/auth";
import type { Classification, PSCEDClassification } from "@/types/records";

import { AdviserCombobox } from "./AdviserCombobox";
import { OwnerPicker } from "./OwnerPicker";
import { HINTS, type MetadataValues } from "./metadataSchema";
import { personName } from "./personName";

/** Each field's element id, so a caller can move focus to the first invalid one. */
export const METADATA_FIELD_IDS: Record<keyof MetadataValues, string> = {
  title: "metadata-title",
  abstract: "metadata-abstract",
  adviser: "metadata-adviser",
  authors: "metadata-author-input",
  keywords: "metadata-keywords",
  owners: "metadata-owners",
  year: "metadata-year",
  origin: "metadata-origin",
  publication_year: "metadata-publication-year",
  previously_published: "metadata-previously-published",
  classification: "metadata-classification",
  psced: "metadata-psced",
  is_ip: "metadata-is-ip",
  requires_ethics_review: "metadata-ethics",
  for_commercialization: "metadata-commercialization",
};

/** The order fields appear in, which is the order focus should try them. */
export const METADATA_FIELD_ORDER: Array<keyof MetadataValues> = [
  "title", "abstract", "adviser", "authors", "keywords", "owners", "year", "origin", "publication_year", "classification", "psced",
];

/** Fields that live inside More details, which must be open to be focused. */
export const MORE_DETAILS_FIELDS: Array<keyof MetadataValues> = [
  "origin", "publication_year", "classification", "psced", "is_ip", "requires_ethics_review", "for_commercialization",
];

/** Server field → form field, so a refusal's field errors land in place. */
export const FORM_FIELD: Record<string, keyof MetadataValues> = {
  title: "title",
  abstract: "abstract",
  adviser: "adviser",
  authors: "authors",
  keywords: "keywords",
  owner_emails: "owners",
  owner_ids: "owners",
  year_accomplished: "year",
  origin: "origin",
  publication_year: "publication_year",
  classification: "classification",
  psced: "psced",
};

/**
 * Move focus to the first invalid field. A field inside More details is
 * focused after `openMore` has opened it, on the next frame.
 */
export function focusFirstInvalid(errors: FieldErrors<MetadataValues>, openMore: () => void) {
  const field = METADATA_FIELD_ORDER.find((name) => errors[name]);
  if (!field) return;
  if (MORE_DETAILS_FIELDS.includes(field)) openMore();
  requestAnimationFrame(() => document.getElementById(METADATA_FIELD_IDS[field])?.focus());
}

interface MetadataFormProps {
  advisers:        AdviserOption[];
  classifications: Classification[];
  psceds:          PSCEDClassification[];
  /** Who is signed in, so they can be shown but not chosen as adviser. */
  selfId:          number | null;
  loadError?:      boolean;
  loadErrorMessage?: string | null;
  /** More details is controlled, so a summary's "Edit hints" can open it. */
  moreOpen:        boolean;
  onMoreOpenChange: (open: boolean) => void;
  /**
   * The record has been submitted, so its Adviser and hints are fixed
   * (IR-507): they are shown, not edited, and the caller does not send them.
   */
  submitted?:      boolean;
  /** Publish-only wording and field rules; omitted in Paper View's edit form. */
  publishRecordType?: "proposal" | "research" | "project";
  /**
   * Shown under the fields Publish can fill in from the PDF (IR-409, IR-833);
   * the form itself knows nothing of where a suggestion came from.
   */
  fieldNotes?:     Partial<Record<Extract<keyof MetadataValues, "title" | "abstract" | "authors" | "keywords" | "publication_year">, ReactNode>>;
}

const MAX_ABSTRACT = 5000;

export function MetadataForm({
  advisers,
  classifications,
  psceds,
  selfId,
  loadError = false,
  loadErrorMessage,
  moreOpen,
  onMoreOpenChange,
  submitted = false,
  publishRecordType,
  fieldNotes,
}: MetadataFormProps) {
  const {
    register,
    control,
    watch,
    setValue,
    formState: { errors },
  } = useFormContext<MetadataValues>();

  const abstract = watch("abstract") ?? "";
  const authors = watch("authors") ?? [];
  const adviserId = watch("adviser");
  const previouslyPublished = watch("previously_published") ?? false;
  const adviser = advisers.find((a) => a.id === adviserId);
  const visibleHints = publishRecordType === "proposal"
    ? HINTS.filter(({ field }) => field !== "for_commercialization") : HINTS;
  const flagged = visibleHints.filter(({ field }) => watch(field));
  const [authorInput, setAuthorInput] = useState("");
  const titleLabel = publishRecordType === "proposal" ? "Proposal title"
    : publishRecordType === "project" ? "Project title"
      : publishRecordType === "research" ? "Research title" : "Title";
  const abstractLabel = publishRecordType === "proposal" ? "Proposal summary"
    : publishRecordType === "project" ? "Project summary" : "Abstract";
  const authorsLabel = publishRecordType === "proposal" || publishRecordType === "project"
    ? "Authors or team members" : "Authors";

  // `register` also returns a `required` slot, which `Select` refuses beside
  // `optional`; the field's requiredness is the schema's, not the DOM's.
  const registerOptionalSelect = (name: "classification" | "psced") => {
    const props = register(name, { setValueAs: (v) => (v === "" || v == null ? undefined : Number(v)) });
    delete props.required;
    return props as Omit<typeof props, "required">;
  };

  const ids = METADATA_FIELD_IDS;
  const errorId = (field: keyof MetadataValues) => `${ids[field]}-error`;
  const describedBy = (field: keyof MetadataValues, hint?: string) =>
    [errors[field] ? errorId(field) : null, hint].filter(Boolean).join(" ") || undefined;

  function addAuthor() {
    const name = authorInput.trim();
    if (name && !authors.includes(name)) {
      setValue("authors", [...authors, name], { shouldValidate: true, shouldDirty: true });
    }
    setAuthorInput("");
  }

  function removeAuthor(name: string) {
    setValue("authors", authors.filter((a) => a !== name), { shouldValidate: true, shouldDirty: true });
  }

  return (
    <div className="flex flex-col gap-section-sm">
      {loadError && (
        <p className={LOAD_ERROR} role="alert">
          <i className="fas fa-circle-exclamation mt-0.5 shrink-0" aria-hidden />
          {loadErrorMessage ?? "We couldn't load the adviser and classification lists. Close this and try again."}
        </p>
      )}

      <Field label={titleLabel} htmlFor={ids.title} error={errors.title?.message} errorId={errorId("title")}>
        <input
          id={ids.title}
          {...register("title")}
          aria-required
          aria-invalid={Boolean(errors.title) || undefined}
          aria-describedby={describedBy("title")}
          className={fieldClasses(Boolean(errors.title))}
        />
        {fieldNotes?.title}
      </Field>

      <Field label="Keywords" htmlFor={ids.keywords} error={errors.keywords?.message} errorId={errorId("keywords")}>
        <input id={ids.keywords} {...register("keywords")}
          aria-invalid={Boolean(errors.keywords)} aria-describedby={describedBy("keywords", "keywords-hint")}
          className={fieldClasses(Boolean(errors.keywords))} />
        <p id="keywords-hint" className="text-small text-ink-quiet">Separate keywords with commas.</p>
        {fieldNotes?.keywords}
      </Field>
      {!submitted && (
        <Field label="Owners" htmlFor={ids.owners} error={errors.owners?.message} errorId={errorId("owners")}>
          <Controller
            name="owners"
            control={control}
            render={({ field }) => (
              <OwnerPicker
                id={ids.owners}
                label="Add an owner"
                mode="many"
                value={field.value ?? []}
                onChange={field.onChange}
                adviserId={watch("adviser") ?? null}
                lockedId={selfId}
                invalid={Boolean(errors.owners)}
                describedBy={describedBy("owners", "owners-hint")}
              />
            )}
          />
          <p id="owners-hint" className="text-small text-ink-quiet">Your group members, by name. You stay an owner; the Adviser can't be one.</p>
        </Field>
      )}

      <div>
        <div className="flex items-baseline justify-between gap-3">
          <FieldLabel htmlFor={ids.abstract} label={abstractLabel} className="mb-1" />
          <span id={`${ids.abstract}-count`} className="text-small text-ink-quiet tabular-nums">
            {abstract.length} / {MAX_ABSTRACT}
          </span>
        </div>
        <textarea
          id={ids.abstract}
          {...register("abstract")}
          aria-required
          rows={4}
          maxLength={MAX_ABSTRACT}
          aria-invalid={Boolean(errors.abstract) || undefined}
          aria-describedby={describedBy("abstract")}
          className={cn(fieldClasses(Boolean(errors.abstract)), "resize-y")}
        />
        {errors.abstract && <FieldError id={errorId("abstract")}>{errors.abstract.message}</FieldError>}
        {fieldNotes?.abstract}
      </div>

      <div className="grid gap-section-sm sm:grid-cols-[minmax(0,1fr)_9rem]">
        {submitted ? (
          <div>
            <p className={LABEL}>Adviser</p>
            <p id={ids.adviser} tabIndex={-1} aria-describedby={`${ids.adviser}-hint`} className="py-2 text-body text-ink">
              {adviser ? personName(adviser) : adviserId ? "Your adviser" : "None recorded"}
            </p>
            <p id={`${ids.adviser}-hint`} className="mt-1 text-small text-ink-quiet">
              Your adviser can't be changed once the record is submitted.
            </p>
          </div>
        ) : (
        <div>
          <FieldLabel htmlFor={ids.adviser} label="Adviser" className="mb-1" />
          <Controller
            control={control}
            name="adviser"
            render={({ field }) => (
              <AdviserCombobox
                id={ids.adviser}
                advisers={advisers}
                value={field.value}
                onChange={(id) => field.onChange(id)}
                onBlur={field.onBlur}
                selfId={selfId}
                invalid={Boolean(errors.adviser)}
                required
                describedBy={describedBy("adviser", `${ids.adviser}-hint`)}
              />
            )}
          />
          {errors.adviser ? (
            <FieldError id={errorId("adviser")}>{errors.adviser.message}</FieldError>
          ) : null}
          <p id={`${ids.adviser}-hint`} className="mt-1 text-small text-ink-quiet">
            The faculty member who supervised this work. They review it first.
          </p>
        </div>
        )}

        {publishRecordType !== "proposal" && (
        <Field label="Year (completed)" htmlFor={ids.year} error={errors.year?.message} errorId={errorId("year")}>
          <input
            id={ids.year}
            aria-required
            type="number"
            inputMode="numeric"
            {...register("year", { valueAsNumber: true })}
            aria-invalid={Boolean(errors.year) || undefined}
            aria-describedby={describedBy("year")}
            className={fieldClasses(Boolean(errors.year))}
          />
        </Field>
        )}
        {!publishRecordType && <Select
          id={ids.origin}
          label="Research origin"
          {...register("origin")}
          error={errors.origin?.message}
          aria-describedby={describedBy("origin")}
        >
          <option value="unknown">Unknown</option>
          <option value="institutional">Institutional ({INSTITUTION.shortName} research)</option>
          <option value="imported_reference">Imported reference</option>
          <option value="synthetic">Synthetic (demonstration or test)</option>
        </Select>}
        {!publishRecordType && <Field label="Publication year" htmlFor={ids.publication_year} error={errors.publication_year?.message} errorId={errorId("publication_year")}>
          <input id={ids.publication_year} type="number" inputMode="numeric" min={1} max={9999}
            {...register("publication_year", { setValueAs: (value) => value == null || value === "" ? null : Number(value) })}
            aria-invalid={Boolean(errors.publication_year) || undefined} aria-describedby={describedBy("publication_year")}
            className={fieldClasses(Boolean(errors.publication_year))} />
          <p className="mt-1 text-small text-ink-quiet">Leave blank if not recorded. This is separate from the completion year.</p>
          {fieldNotes?.publication_year}
        </Field>}
      </div>

      <div>
        <FieldLabel htmlFor={ids.authors} label={authorsLabel} className="mb-1" />
        <div className="flex gap-2">
          <input
            id={ids.authors}
            aria-required
            value={authorInput}
            onChange={(e) => setAuthorInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                addAuthor();
              }
            }}
            aria-invalid={Boolean(errors.authors) || undefined}
            aria-describedby={describedBy("authors", `${ids.authors}-hint`)}
            placeholder="Full name, then Enter"
            className={fieldClasses(Boolean(errors.authors))}
          />
          <button type="button" onClick={addAuthor} className={cn(PILL_SECONDARY, FOCUS_RING, "min-h-0 shrink-0 px-4")}>
            Add
          </button>
        </div>
        <p id={`${ids.authors}-hint`} className="mt-1 text-small text-ink-quiet">
          Yourself and every co-author, in the order they should be credited.
        </p>
        {authors.length > 0 && (
          <ul aria-label="Authors added" className="mt-2 flex flex-wrap gap-2">
            {authors.map((name) => (
              <li
                key={name}
                className="inline-flex items-center gap-1.5 rounded-full bg-selected py-1 pl-3 pr-1 text-small text-ink"
              >
                {name}
                <button
                  type="button"
                  onClick={() => removeAuthor(name)}
                  aria-label={`Remove ${name}`}
                  className={cn("rounded-full p-1 text-ink-quiet hover:text-ink", FOCUS_RING)}
                >
                  <i className="fas fa-xmark text-label" aria-hidden />
                </button>
              </li>
            ))}
          </ul>
        )}
        {errors.authors && (
          <FieldError id={errorId("authors")}>
            {errors.authors.message ?? "Add at least one author."}
          </FieldError>
        )}
        {fieldNotes?.authors}
      </div>

      <details
        open={moreOpen}
        onToggle={(e) => onMoreOpenChange((e.currentTarget as HTMLDetailsElement).open)}
        className="rounded-card border border-divider"
      >
        <summary className={cn("cursor-pointer select-none rounded-card px-4 py-3 text-body font-medium text-ink", FOCUS_RING)}>
          More details
          <span className="ml-2 font-normal text-ink-quiet">Field, PSCED and hints for your adviser</span>
        </summary>
        <div className="flex flex-col gap-section border-t border-divider px-4 py-4">
          {publishRecordType && (
            <div className="flex flex-col gap-section-sm">
              <Select id={ids.origin} label="Research origin" {...register("origin")} error={errors.origin?.message}
                aria-describedby={describedBy("origin")}>
                <option value="unknown">Unknown</option>
                <option value="institutional">Institutional ({INSTITUTION.shortName} research)</option>
                <option value="imported_reference">Imported reference</option>
                <option value="synthetic">Synthetic (demonstration or test)</option>
              </Select>
              {publishRecordType !== "proposal" && (
                <fieldset>
                  <legend className="text-body font-medium text-ink">Publication details</legend>
                  <div className="mt-2 flex items-start gap-2.5">
                    <input id={ids.previously_published} type="checkbox"
                      {...register("previously_published", { onChange: (event) => {
                        if (!event.target.checked) setValue("publication_year", null, { shouldValidate: true, shouldDirty: true });
                      } })}
                      className={cn(CHECKBOX, "mt-1")} />
                    <label htmlFor={ids.previously_published} className="text-body text-ink-quiet">
                      This work has already been published
                    </label>
                  </div>
                  {(previouslyPublished || fieldNotes?.publication_year != null) && (
                    <Field label="Publication year" htmlFor={ids.publication_year}
                      error={errors.publication_year?.message} errorId={errorId("publication_year")}>
                      <input id={ids.publication_year} type="number" inputMode="numeric" min={1} max={9999}
                        {...register("publication_year", { setValueAs: (value) => value == null || value === "" ? null : Number(value) })}
                        aria-required aria-invalid={Boolean(errors.publication_year) || undefined}
                        aria-describedby={describedBy("publication_year")}
                        className={fieldClasses(Boolean(errors.publication_year))} />
                      <p className="mt-1 text-small text-ink-quiet">This is separate from the completion year.</p>
                      {fieldNotes?.publication_year}
                    </Field>
                  )}
                </fieldset>
              )}
            </div>
          )}
          <div className="grid gap-section sm:grid-cols-2">
            <Select
              id={ids.classification}
              label="Field of research"
              optional
              {...registerOptionalSelect("classification")}
            >
              <option value="">Not set</option>
              {choosableAreas(classifications, [watch("classification")]).map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </Select>
            <Select
              id={ids.psced}
              label="PSCED classification"
              optional
              {...registerOptionalSelect("psced")}
            >
              <option value="">Not set</option>
              {psceds.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </Select>
          </div>

          {submitted ? (
            <div>
              <p className="text-body font-medium text-ink">Flagged for your adviser</p>
              <p className="mt-1 text-small text-ink-quiet">
                These can't be changed once the record is submitted.
              </p>
              {flagged.length > 0 ? (
                <ul aria-label="Flagged for your adviser" className="mt-3 flex flex-col gap-1.5">
                  {flagged.map(({ field, summary }) => (
                    <li key={field} className="text-body text-ink-quiet">{summary}</li>
                  ))}
                </ul>
              ) : (
                <p className="mt-3 text-body text-ink-quiet">Nothing was flagged.</p>
              )}
            </div>
          ) : (
          <fieldset aria-describedby="metadata-hints-note">
            <legend className="text-body font-medium text-ink">Flag for your adviser</legend>
            <p id="metadata-hints-note" className="mt-1 text-small text-ink-quiet">
              {publishRecordType === "proposal"
                ? "These are information for your Adviser while they review your Proposal. Proposals aren't routed to specialist offices."
                : "Your Adviser sees these as information. They decide which offices, if any, review your work."}
            </p>
            <div className="mt-3 flex flex-col gap-2.5">
              {visibleHints.map(({ field, label }) => (
                <div key={field} className="flex items-start gap-2.5">
                  <input id={ids[field]} type="checkbox" {...register(field)} className={cn(CHECKBOX, "mt-1")} />
                  <label htmlFor={ids[field]} className="text-body text-ink-quiet">{label}</label>
                </div>
              ))}
            </div>
          </fieldset>
          )}
        </div>
      </details>
    </div>
  );
}

function Field({
  label,
  htmlFor,
  error,
  errorId,
  children,
}: {
  label: string;
  htmlFor: string;
  error?: string;
  errorId: string;
  children: ReactNode;
}) {
  return (
    <div>
      <FieldLabel htmlFor={htmlFor} label={label} className="mb-1" />
      {children}
      {error && <FieldError id={errorId}>{error}</FieldError>}
    </div>
  );
}
