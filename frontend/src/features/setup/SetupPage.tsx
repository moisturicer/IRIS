/**
 * RDCO's Setup page (ADR-063 decision 9): three sections, switched at the top
 * and kept in the address: Requirements & Templates (IR-971), Areas (`?section=areas`,
 * IR-1397, in `AreasSection.tsx`) and the Notice
 * (`?section=notice`, IR-972, in `NoticeSection.tsx`). Only the open section
 * is read.
 *
 * Requirements & Templates (decisions 1-12): one tab per record type: its description, then its requirements in order.
 * The Manuscript is a fixed first row: its description and Template can be
 * edited, but it can't be removed or made Optional. RDCO adds, edits, reorders
 * and removes the rest. A requirement's label is Required or Optional and never
 * blocks submitting. Removing one a paper has used hides it and keeps its
 * files; an unused one is deleted. A Template is a PDF, Word, spreadsheet or
 * image file up to 50 MB, and always downloads.
 *
 * Every change is saved at once and audited by the server.
 *
 * Requirements & Templates is Guidelines in edit mode (`Handbook`): the same
 * record-type rail, the same numbered rows in the same order, each row
 * carrying its edit controls and its Template slot, so RDCO edits exactly
 * what everyone reads.
 */
import { useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent, type ReactNode } from "react";
import { useSearchParams } from "react-router-dom";
import {
  setupApi, TEMPLATE_ACCEPT, type RequirementFields, type SetupRecordType, type SetupRequirement,
} from "@/api/setup";
import { Handbook, RAIL_LIST, RailCaption, railItemClass } from "@/components/layout/Handbook";
import { PageHeader } from "@/components/layout/PageHeader";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { InterruptedState } from "@/components/shared/InterruptedState";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { PlainTextWithLinks } from "@/components/shared/PlainTextWithLinks";
import { RequirementLabel } from "./RequirementLabel";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { fieldClasses, LABEL, WARNING_NOTICE } from "@/components/ui/fieldClasses";
import { SELECTED_SEGMENT } from "@/components/ui/highlightRoles";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { Spinner } from "@/components/ui/Spinner";
import { useApiRead } from "@/hooks/useApiRead";
import { errorDetail } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import { cn, downloadBlob } from "@/lib/utils";
import { setupTourSteps, STAFF_TOUR_TARGETS } from "@/features/admin/staffTours";
import { usePageTour } from "@/features/onboarding/usePageTour";
import { IP_KIND_LABELS, type IpKind } from "@/types/records";
import AreasSection from "./AreasSection";
import NoticeSection from "./NoticeSection";

const MAX_TEMPLATE_BYTES = 50 * 1024 * 1024;
const MAX_DESCRIPTION = 2000;

/** Only a list of record types is usable; anything else is a failed read (CODING_STANDARDS F1). */
function isRecordTypeList(data: unknown): data is SetupRecordType[] {
  return Array.isArray(data) && data.every(
    (rt) => rt && typeof rt.id === "number" && typeof rt.name === "string" && Array.isArray(rt.requirements),
  );
}

/** What the page says after a change: an outcome, or why it didn't happen. */
type Outcome = { kind: "done" | "failed"; text: string } | null;

const SECTIONS = [
  { value: "requirements", label: "Requirements & Templates" },
  { value: "areas", label: "Areas" },
  { value: "notice", label: "Notice" },
] as const;
type Section = (typeof SECTIONS)[number]["value"];

export default function SetupPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const asked = searchParams.get("section");
  const section: Section = asked === "notice" || asked === "areas" ? asked : "requirements";
  const sectionsId = useId();
  const tabRefs = useRef<Record<Section, HTMLButtonElement | null>>({ requirements: null, areas: null, notice: null });
  // What Requirements & Templates has drawn: null while its first read is
  // out, then whether a record type's requirements are on screen.
  const [requirementsShown, setRequirementsShown] = useState<boolean | null>(null);

  // RDCO's tour (IR-1394), once the record types are read, so it walks them.
  const tour = usePageTour("setup", {
    ready: section !== "requirements" || requirementsShown !== null,
    steps: setupTourSteps({ requirements: section === "requirements" && requirementsShown === true }),
  });

  const open = (next: Section) => {
    const params = new URLSearchParams(searchParams);
    if (next === "requirements") params.delete("section");
    else params.set("section", next);
    setSearchParams(params, { replace: true });
  };

  /* The ARIA tabs pattern: arrows move between the sections. */
  const onKey = (event: KeyboardEvent<HTMLButtonElement>) => {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    event.preventDefault();
    const i = SECTIONS.findIndex((s) => s.value === section);
    const next = SECTIONS[(i + step + SECTIONS.length) % SECTIONS.length].value;
    open(next);
    tabRefs.current[next]?.focus();
  };

  return (
    <div>
      <PageHeader
        title="Setup"
        description="What each record type asks for, the forms people download, how each type is described, the Areas papers and Calls are tagged with, and the data notice. Changes show at once wherever they appear."
      />
      <div
        id={STAFF_TOUR_TARGETS.setup.sections}
        role="tablist"
        aria-label="Setup sections"
        className="mb-8 inline-flex max-w-full flex-wrap gap-0.5 rounded-control bg-selected p-0.5"
      >
        {SECTIONS.map(({ value, label }) => (
          <button
            key={value}
            ref={(el) => { tabRefs.current[value] = el; }}
            type="button"
            role="tab"
            id={`${sectionsId}-${value}`}
            aria-selected={value === section}
            aria-controls={`${sectionsId}-panel`}
            tabIndex={value === section ? 0 : -1}
            onClick={() => open(value)}
            onKeyDown={onKey}
            className={cn(
              "rounded-control px-4 py-1.5 text-small font-semibold touch:min-h-11",
              value === section ? SELECTED_SEGMENT : "text-ink-quiet hover:text-ink",
              COLOUR_TRANSITION,
              FOCUS_RING,
            )}
          >
            {label}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`${sectionsId}-panel`} aria-labelledby={`${sectionsId}-${section}`}>
        {section === "notice" ? <NoticeSection />
          : section === "areas" ? <AreasSection />
          : <RequirementsSection onShown={setRequirementsShown} />}
      </div>
      {tour}
    </div>
  );
}

/** `onShown`: null while the first read is out, then whether a type's requirements are drawn (the tour's). */
function RequirementsSection({ onShown }: { onShown?: (shown: boolean | null) => void }) {
  const read = useApiRead((signal) => setupApi.recordTypes({ signal }).then((r) => r.data), []);
  const [types, setTypes] = useState<SetupRecordType[] | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [outcome, setOutcome] = useState<Outcome>(null);
  const tabsId = useId();

  useEffect(() => {
    const data = read.data;
    if (read.status !== "ready" || !isRecordTypeList(data)) return;
    setTypes(data);
    setSelected((current) => current ?? data[0]?.id ?? null);
  }, [read.status, read.data]);

  /** Re-read after a change, keeping the page on screen meanwhile. */
  const refresh = async () => {
    try {
      const { data } = await setupApi.recordTypes();
      if (isRecordTypeList(data)) setTypes(data);
    } catch {
      setOutcome({ kind: "failed", text: "Your change was saved, but the list didn't reload. Refresh the page." });
    }
  };

  const act: Act = async (work, done, fallback, onFailed) => {
    setOutcome(null);
    try {
      await work();
      await refresh();
      setOutcome({ kind: "done", text: done });
      return true;
    } catch (err) {
      const text = errorDetail(err, fallback);
      if (onFailed) onFailed(text);
      else setOutcome({ kind: "failed", text });
      return false;
    }
  };

  const current = types?.find((rt) => rt.id === selected) ?? null;
  // A list that arrived but is not yet drawn is still loading, as far as the tour goes.
  const waiting = !types && (read.status === "loading" || (read.status === "ready" && isRecordTypeList(read.data)));
  const shown = waiting ? null : Boolean(current);
  useEffect(() => { onShown?.(shown); }, [shown, onShown]);
  const typeTabs = useRef<Record<number, HTMLButtonElement | null>>({});

  const choose = (id: number) => {
    setSelected(id);
    setOutcome(null);
  };

  /** A type RDCO adds (IR-1380): it opens at once, ready for its requirements. */
  const addType = async (name: string): Promise<string | null> => {
    setOutcome(null);
    try {
      const { data } = await setupApi.addRecordType({ name });
      await refresh();
      setSelected(data.id);
      setOutcome({ kind: "done", text: `${data.name} is added. It follows the Thesis / Research review steps.` });
      return null;
    } catch (err) {
      return errorDetail(err, "The record type wasn't added. Try again.");
    }
  };

  /* The ARIA tabs pattern: arrows (either axis, since the rail turns) move between record types. */
  const onTypeKey = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (!types?.length) return;
    const step = event.key === "ArrowDown" || event.key === "ArrowRight" ? 1
      : event.key === "ArrowUp" || event.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    event.preventDefault();
    const i = types.findIndex((rt) => rt.id === selected);
    const next = types[(i + step + types.length) % types.length].id;
    choose(next);
    typeTabs.current[next]?.focus();
  };

  return (
    <div>
      {read.status === "interrupted" && !types ? (
        <InterruptedState what="setup" onRetry={read.retry} framed />
      ) : read.status === "failed" && !types ? (
        <LoadFailedAlert message={failureMessage(read.error, { lead: "Setup didn't load." })} onRetry={read.retry} />
      ) : !types ? (
        read.status === "ready" ? (
          <div className="space-y-3 rounded-card border border-divider bg-surface p-5">
            <p role="alert" className="text-small text-ink-quiet">Setup didn&apos;t load: IRIS sent an answer this page can&apos;t read. Try again.</p>
            <Button type="button" variant="outline" onClick={read.retry}>Try again</Button>
          </div>
        ) : (
          <p role="status" className="flex items-center gap-2 text-small text-ink-quiet">
            <Spinner size="sm" />
            Loading setup…
          </p>
        )
      ) : (
        <Handbook
          rail={
            <div id={STAFF_TOUR_TARGETS.setup.types}>
              <RailCaption id={`${tabsId}-caption`}>Record types</RailCaption>
              <div
                role="tablist"
                aria-label="Record types"
                aria-orientation="vertical"
                className={RAIL_LIST}
              >
                {types.map((rt) => (
                  <button
                    key={rt.id}
                    ref={(el) => { typeTabs.current[rt.id] = el; }}
                    type="button"
                    role="tab"
                    id={`${tabsId}-tab-${rt.id}`}
                    aria-selected={rt.id === selected}
                    aria-controls={`${tabsId}-panel`}
                    tabIndex={rt.id === selected ? 0 : -1}
                    onClick={() => choose(rt.id)}
                    onKeyDown={onTypeKey}
                    className={cn(railItemClass(rt.id === selected), "text-left")}
                  >
                    {rt.name}
                    {rt.retired && <span className="text-small text-ink-quiet"> (Retired)</span>}
                  </button>
                ))}
              </div>
              <AddRecordType onAdd={addType} />
            </div>
          }
        >
          <div aria-live="polite">
            {outcome && (
              outcome.kind === "done"
                ? (
                  <p role="status" className="mb-6 flex items-start gap-2 text-small text-ink-quiet">
                    <i className="fas fa-check mt-1 text-ink" aria-hidden />
                    <span>{outcome.text}</span>
                  </p>
                )
                : <p role="alert" className={cn(WARNING_NOTICE, "mb-6")}>{outcome.text}</p>
            )}
          </div>

          {current && (
            <div
              role="tabpanel"
              id={`${tabsId}-panel`}
              aria-labelledby={`${tabsId}-tab-${current.id}`}
              className="divide-y divide-divider"
            >
              <TypeSettings key={`s-${current.id}`} recordType={current} act={act} />
              <TypeDescription key={`d-${current.id}`} recordType={current} act={act} />
              <Requirements key={`r-${current.id}`} recordType={current} act={act} />
            </div>
          )}
        </Handbook>
      )}
    </div>
  );
}

/**
 * Run a change, re-read the list and say what happened. A failure is the
 * page's warning unless `onFailed` takes it: a popup does, because the page's
 * line sits behind its backdrop (IR-1315).
 */
type Act = (
  work: () => Promise<unknown>, done: string, fallback: string, onFailed?: (text: string) => void,
) => Promise<boolean>;

/* -------------------------------------------------------------------------- */
/* RDCO's own record types (IR-1380)                                          */
/* -------------------------------------------------------------------------- */

function AddRecordType({ onAdd }: { onAdd: (name: string) => Promise<string | null> }) {
  const id = useId();
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const add = async (event: FormEvent) => {
    event.preventDefault();
    if (!name.trim()) {
      setProblem("Give the record type a name.");
      return;
    }
    setBusy(true);
    const refused = await onAdd(name.trim());
    setBusy(false);
    setProblem(refused);
    if (!refused) setName("");
  };

  return (
    <form onSubmit={(e) => void add(e)} className="mt-4 space-y-2" noValidate>
      <label htmlFor={id} className={LABEL}>New record type</label>
      <input
        id={id}
        value={name}
        maxLength={200}
        onChange={(e) => setName(e.target.value)}
        aria-invalid={Boolean(problem) || undefined}
        aria-describedby={problem ? `${id}-problem` : undefined}
        className={fieldClasses(Boolean(problem))}
      />
      {problem && <p id={`${id}-problem`} role="alert" className="text-small text-accent">{problem}</p>}
      <Button type="submit" variant="outline" size="sm" loading={busy}>Add record type</Button>
    </form>
  );
}

/**
 * Rename, retire or restore a type RDCO added. The three defaults are fixed:
 * the review steps find them by name.
 */
function TypeSettings({ recordType, act }: { recordType: SetupRecordType; act: Act }) {
  const fieldId = useId();
  const [name, setName] = useState(recordType.name);
  const [saving, setSaving] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [retiring, setRetiring] = useState(false);

  if (recordType.default) {
    return (
      <section aria-labelledby={`${fieldId}-title`} className="pb-8">
        <h2 id={`${fieldId}-title`} className="font-display text-section font-semibold text-ink">Record type</h2>
        <p className="mt-2 text-small text-ink-quiet">
          {recordType.name} is one of the three default types, so it can&apos;t be renamed or retired.
          Its description, documents and templates can still be changed below.
        </p>
      </section>
    );
  }

  const rename = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    await act(
      () => setupApi.describe(recordType.id, { name: name.trim() }),
      `The record type is now called ${name.trim()}.`,
      "The name wasn't saved. Try again.",
    );
    setSaving(false);
  };

  const setRetired = async (retired: boolean) => {
    setRetiring(true);
    await act(
      () => setupApi.describe(recordType.id, { retired }),
      retired
        ? `${recordType.name} is retired. Papers already filed under it keep it.`
        : `${recordType.name} is back in use.`,
      retired ? "It wasn't retired. Try again." : "It wasn't restored. Try again.",
    );
    setRetiring(false);
    setConfirming(false);
  };

  return (
    <section aria-labelledby={`${fieldId}-title`} className="pb-8">
      <h2 id={`${fieldId}-title`} className="font-display text-section font-semibold text-ink">Record type</h2>
      <p className="mt-2 text-small text-ink-quiet">
        A type RDCO added. It follows the Thesis / Research review steps: the Adviser sends it to RDCO,
        offices review it and RDCO publishes it.
      </p>
      {recordType.retired && (
        <p className={cn(WARNING_NOTICE, "mt-3")}>
          Retired: Publish and Import Records don&apos;t offer it. Papers already filed under it keep it.
        </p>
      )}
      <form onSubmit={(e) => void rename(e)} className="mt-4 space-y-3">
        <div>
          <label htmlFor={fieldId} className={LABEL}>Name</label>
          <input
            id={fieldId}
            value={name}
            maxLength={200}
            onChange={(e) => setName(e.target.value)}
            className={fieldClasses(false)}
          />
        </div>
        <div className="flex flex-wrap gap-2">
          <Button type="submit" variant="outline" loading={saving}
            disabled={!name.trim() || name.trim() === recordType.name}>
            Save name
          </Button>
          {recordType.retired ? (
            <Button type="button" variant="outline" loading={retiring} onClick={() => void setRetired(false)}>
              Restore
            </Button>
          ) : (
            <Button type="button" variant="outline" onClick={() => setConfirming(true)}>
              Retire
            </Button>
          )}
        </div>
      </form>
      <ConfirmDialog
        open={confirming}
        title={`Retire ${recordType.name}?`}
        message="Publish and Import Records will stop offering it, and Guidelines will stop showing it. Papers already filed under it keep it, and you can restore it later."
        confirmLabel="Retire"
        danger
        confirming={retiring}
        onConfirm={() => void setRetired(true)}
        onCancel={() => setConfirming(false)}
      />
    </section>
  );
}

/* -------------------------------------------------------------------------- */
/* The record type's description                                              */
/* -------------------------------------------------------------------------- */

function TypeDescription({ recordType, act }: { recordType: SetupRecordType; act: Act }) {
  const fieldId = useId();
  const [text, setText] = useState(recordType.description);
  const [saving, setSaving] = useState(false);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    await act(
      () => setupApi.describe(recordType.id, { description: text }),
      `${recordType.name}'s description is saved.`,
      "The description wasn't saved. Try again.",
    );
    setSaving(false);
  };

  return (
    <section aria-labelledby={`${fieldId}-title`} className="pb-8">
      <h2 id={`${fieldId}-title`} className="font-display text-section font-semibold text-ink">Description</h2>
      <form onSubmit={(e) => void save(e)} className="mt-4 space-y-3">
        <div>
          <label htmlFor={fieldId} className={LABEL}>What a {recordType.name} is</label>
          <p className="mb-2 text-small text-ink-quiet">
            Shown at the top of this type&apos;s Guidelines. Plain text: line breaks are kept and web links become clickable.
          </p>
          <textarea
            id={fieldId}
            value={text}
            maxLength={MAX_DESCRIPTION}
            onChange={(e) => setText(e.target.value)}
            rows={3}
            className={fieldClasses(false)}
          />
        </div>
        <Button type="submit" variant="outline" loading={saving} disabled={text === recordType.description}>
          Save description
        </Button>
      </form>
    </section>
  );
}

/* -------------------------------------------------------------------------- */
/* Requirements & Templates                                                   */
/* -------------------------------------------------------------------------- */

function Requirements({ recordType, act }: { recordType: SetupRecordType; act: Act }) {
  const titleId = useId();
  const [removing, setRemoving] = useState<SetupRequirement | null>(null);
  const [busy, setBusy] = useState(false);
  const list = recordType.requirements;

  const move = (index: number, by: -1 | 1) => {
    const order = list.map((r) => r.id);
    const [moved] = order.splice(index, 1);
    order.splice(index + by, 0, moved);
    void act(
      () => setupApi.reorder(recordType.id, order),
      `${list[index].name} moved ${by < 0 ? "up" : "down"}.`,
      "The order wasn't saved. Try again.",
    );
  };

  const remove = async () => {
    if (!removing) return;
    setBusy(true);
    const target = removing;
    await act(
      () => setupApi.removeRequirement(target.id),
      target.in_use
        ? `${target.name} is hidden. Papers that have files in it keep them.`
        : `${target.name} is removed.`,
      `${target.name} wasn't removed. Try again.`,
    );
    setBusy(false);
    setRemoving(null);
  };

  return (
    <section id={STAFF_TOUR_TARGETS.setup.requirements} aria-labelledby={titleId} className="pt-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id={titleId} className="font-display text-section font-semibold text-ink">Requirements &amp; Templates</h2>
        <AddRequirement recordType={recordType} act={act} />
      </div>
      <p className="mt-1 text-small text-ink-quiet">
        Required and Optional are labels. They tell people what RDCO expects and never stop anyone submitting.
        A Template is a PDF, Word, spreadsheet or image up to 50 MB, and people download it.
      </p>

      <ol aria-label={`${recordType.name} requirements`} className="mt-6 divide-y divide-divider border-y border-divider">
        <li className="py-4">
          <ManuscriptRow recordType={recordType} act={act} />
        </li>
        {list.map((requirement, index) => (
          <li key={requirement.id} className="py-4">
            <RequirementRow
              number={index + 2}
              requirement={requirement}
              recordType={recordType}
              act={act}
              onMoveUp={index > 0 ? () => move(index, -1) : undefined}
              onMoveDown={index < list.length - 1 ? () => move(index, 1) : undefined}
              onRemove={() => setRemoving(requirement)}
            />
          </li>
        ))}
      </ol>

      <ConfirmDialog
        open={removing !== null}
        title={removing ? `Remove ${removing.name}?` : ""}
        message={
          removing?.in_use
            ? "Papers already have files in it, so it will be hidden: it leaves this list, Publish, Guidelines and new document requests, and the files stay on their papers."
            : "Nobody has used it yet, so it will be deleted."
        }
        confirmLabel="Remove"
        danger
        confirming={busy}
        onConfirm={() => void remove()}
        onCancel={() => setRemoving(null)}
      />
    </section>
  );
}

/**
 * One requirement as Guidelines draws it, numbered in the margin, with its
 * edit controls at the end of the name line. `aria-label` names the group so a
 * row is found by its requirement.
 */
function RowFrame({ number, label, head, actions, children }: {
  number: number;
  label: string;
  head: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div role="group" aria-label={label} className="grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-3 handbook-wide:gap-x-6">
      <span aria-hidden className="pt-1 text-small tabular-nums text-ink-quiet">{number}</span>
      <div className="min-w-0 space-y-2">
        <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
          <div className="flex min-w-0 flex-wrap items-center gap-2 pt-0.5">{head}</div>
          {actions && <div className="flex flex-wrap items-center gap-1">{actions}</div>}
        </div>
        {children}
      </div>
    </div>
  );
}

function ManuscriptRow({ recordType, act }: { recordType: SetupRecordType; act: Act }) {
  const [editing, setEditing] = useState(false);
  const { description, template_name } = recordType.manuscript;

  return (
    <RowFrame
      number={1}
      label="Manuscript"
      head={<>
        <h3 className="text-heading font-semibold text-ink">Manuscript</h3>
        <RequirementLabel required />
      </>}
      actions={editing ? undefined : (
        <Button type="button" variant="ghost" size="sm" onClick={() => setEditing(true)}>
          Edit description
        </Button>
      )}
    >
      <p className="text-small text-ink-quiet">Always first. It can&apos;t be removed or made Optional.</p>
      {editing ? (
        <DescriptionOnlyForm
          initial={description}
          label="Manuscript description"
          onCancel={() => setEditing(false)}
          onSave={async (text) => {
            const ok = await act(
              () => setupApi.describe(recordType.id, { manuscript_description: text }),
              "The Manuscript's description is saved.",
              "The description wasn't saved. Try again.",
            );
            if (ok) setEditing(false);
          }}
        />
      ) : (
        description && <PlainTextWithLinks text={description} className="text-small text-justified text-ink-quiet" />
      )}
      <TemplateControls
        owner="the Manuscript"
        templateName={template_name}
        act={act}
        upload={(file) => setupApi.setManuscriptTemplate(recordType.id, file)}
        remove={() => setupApi.removeManuscriptTemplate(recordType.id)}
        download={() => setupApi.downloadManuscriptTemplate(recordType.id)}
      />
    </RowFrame>
  );
}

function RequirementRow({
  number, requirement, recordType, act, onMoveUp, onMoveDown, onRemove,
}: {
  number: number;
  requirement: SetupRequirement;
  recordType: SetupRecordType;
  act: Act;
  onMoveUp?: () => void;
  onMoveDown?: () => void;
  onRemove: () => void;
}) {
  const [editing, setEditing] = useState(false);

  if (editing) {
    return (
      <div className="rounded-card border border-divider bg-selected p-5">
      <RequirementForm
        title={`Edit ${requirement.name}`}
        initial={requirement}
        submitLabel="Save"
        onCancel={() => setEditing(false)}
        onSubmit={async (fields) => {
          const ok = await act(
            () => setupApi.editRequirement(requirement.id, fields),
            `${fields.name} is saved.`,
            `${requirement.name} wasn't saved. Try again.`,
          );
          if (ok) setEditing(false);
          return ok;
        }}
        siblings={recordType.requirements.filter((r) => r.id !== requirement.id)}
      />
      </div>
    );
  }

  return (
    <RowFrame
      number={number}
      label={requirement.name}
      head={<>
        <h3 className="text-heading font-semibold text-ink">{requirement.name}</h3>
        <RequirementLabel required={requirement.is_required} />
      </>}
      actions={<>
        <Button type="button" variant="ghost" size="sm" onClick={() => setEditing(true)}>
          Edit
        </Button>
        <Button
          type="button" variant="ghost" size="icon" disabled={!onMoveUp} onClick={onMoveUp}
          aria-label={`Move up ${requirement.name}`} title="Move up"
        >
          <i className="fas fa-arrow-up" aria-hidden />
        </Button>
        <Button
          type="button" variant="ghost" size="icon" disabled={!onMoveDown} onClick={onMoveDown}
          aria-label={`Move down ${requirement.name}`} title="Move down"
        >
          <i className="fas fa-arrow-down" aria-hidden />
        </Button>
        <Button type="button" variant="ghost" size="sm" onClick={onRemove} aria-label={`Remove ${requirement.name}`}>
          Remove
        </Button>
      </>}
    >
      {requirement.description && (
        <PlainTextWithLinks text={requirement.description} className="text-small text-justified text-ink-quiet" />
      )}
      <TemplateControls
        owner={requirement.name}
        templateName={requirement.template_name}
        act={act}
        upload={(file) => setupApi.setTemplate(requirement.id, file)}
        remove={() => setupApi.removeTemplate(requirement.id)}
        download={() => setupApi.downloadTemplate(requirement.id)}
      />
    </RowFrame>
  );
}

/* -------------------------------------------------------------------------- */
/* Templates                                                                  */
/* -------------------------------------------------------------------------- */

function TemplateControls({
  owner, templateName, act, upload, remove, download,
}: {
  owner: string;
  templateName: string;
  act: Act;
  upload: (file: File) => Promise<unknown>;
  remove: () => Promise<unknown>;
  download: () => Promise<{ data: Blob }>;
}) {
  const inputId = useId();
  const input = useRef<HTMLInputElement>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [working, setWorking] = useState(false);

  const choose = async (file: File | undefined) => {
    if (input.current) input.current.value = "";
    if (!file) return;
    setProblem(null);
    if (file.size > MAX_TEMPLATE_BYTES) {
      setProblem(`${file.name} is over the 50 MB limit.`);
      return;
    }
    setWorking(true);
    await act(
      () => upload(file),
      `${file.name} is now the Template for ${owner}.`,
      "The Template wasn't uploaded. Try again.",
    );
    setWorking(false);
  };

  const save = async () => {
    setProblem(null);
    try {
      const { data } = await download();
      downloadBlob(data, templateName);
    } catch (err) {
      setProblem(errorDetail(err, "The Template didn't download. Try again."));
    }
  };

  return (
    <div className="pt-1">
      <div
        className={cn(
          "flex flex-wrap items-center gap-x-2 gap-y-1 text-small text-ink-quiet",
          // A file on record is a boxed attachment; an empty slot is one quiet line.
          templateName && "rounded-control border border-divider bg-surface px-3 py-2",
        )}
      >
        <i className={cn("fas", templateName ? "fa-file-lines text-ink-quiet" : "fa-file text-ink-quiet")} aria-hidden />
        {templateName ? (
          <button
            type="button"
            onClick={() => void save()}
            className={cn("min-w-0 break-all rounded-control text-left font-medium text-accent underline underline-offset-2", FOCUS_RING)}
            aria-label={`Download the Template for ${owner}, ${templateName}`}
          >
            {templateName}
          </button>
        ) : (
          <span className="text-ink-quiet">No Template</span>
        )}
        <span className="flex-1" />
        <input
          ref={input}
          id={inputId}
          type="file"
          accept={TEMPLATE_ACCEPT}
          className="sr-only"
          tabIndex={-1}
          aria-label={`Template file for ${owner}`}
          onChange={(e) => void choose(e.target.files?.[0])}
        />
        <Button
          type="button" variant="outline" size="sm" loading={working}
          onClick={() => input.current?.click()}
          aria-label={templateName ? `Replace the Template for ${owner}` : `Upload Template for ${owner}`}
        >
          {templateName ? "Replace" : "Upload Template"}
        </Button>
        {templateName && (
          <Button
            type="button" variant="ghost" size="sm"
            aria-label={`Remove the Template for ${owner}`}
            onClick={() => void act(remove, `The Template for ${owner} is removed.`,
                                    "The Template wasn't removed. Try again.")}
          >
            Remove
          </Button>
        )}
      </div>
      {problem && <p role="alert" className="mt-1 text-small text-accent">{problem}</p>}
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* Forms                                                                      */
/* -------------------------------------------------------------------------- */

/**
 * Adding a requirement starts from the section's heading and is a popup
 * (IR-1315). Closing it by X, Escape, the backdrop or Cancel throws away what
 * was typed, with no question: the form is mounted only while open, so the
 * next open starts empty. The new requirement still goes last.
 */
function AddRequirement({ recordType, act }: { recordType: SetupRecordType; act: Act }) {
  const [open, setOpen] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const close = () => {
    setOpen(false);
    setProblem(null);
  };

  return (
    <>
      <Button type="button" variant="outline" onClick={() => setOpen(true)}>
        <i className="fas fa-plus" aria-hidden />
        Add a requirement
      </Button>
      {open && (
        <RequirementForm
          title={`Add a requirement to ${recordType.name}`}
          initial={{ name: "", is_required: false, description: "", ip_kind: "" }}
          submitLabel="Add requirement"
          onCancel={close}
          siblings={recordType.requirements}
          dialog={{ problem }}
          onSubmit={async (fields) => {
            setProblem(null);
            const ok = await act(
              () => setupApi.addRequirement(recordType.id, fields),
              `${fields.name} is added to ${recordType.name}.`,
              "The requirement wasn't added. Try again.",
              setProblem,
            );
            if (ok) close();
            return ok;
          }}
        />
      )}
    </>
  );
}

/**
 * A requirement's Name, label and Description. Inline for Edit; with `dialog`
 * it is the Add popup, titled by the Modal, its actions in the footer and the
 * server's refusal (`dialog.problem`) shown inside it.
 */
function RequirementForm({
  title, initial, submitLabel, onSubmit, onCancel, siblings, dialog,
}: {
  title: string;
  initial: RequirementFields;
  submitLabel: string;
  onSubmit: (fields: RequirementFields) => Promise<boolean>;
  onCancel: () => void;
  siblings: SetupRequirement[];
  dialog?: { problem: string | null };
}) {
  const id = useId();
  const nameRef = useRef<HTMLInputElement>(null);
  const inDialog = Boolean(dialog);
  const [name, setName] = useState(initial.name);
  const [required, setRequired] = useState(initial.is_required);
  const [description, setDescription] = useState(initial.description);
  const [ipKind, setIpKind] = useState<IpKind | "">(initial.ip_kind ?? "");
  const [nameError, setNameError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const clean = name.trim();
    if (!clean) return setNameError("Give the requirement a name.");
    if (clean.toLowerCase() === "manuscript") return setNameError("The Manuscript is always the first requirement.");
    if (siblings.some((s) => s.name.toLowerCase() === clean.toLowerCase())) {
      return setNameError("This record type already has a requirement with that name.");
    }
    setNameError(null);
    setSaving(true);
    await onSubmit({ name: clean, is_required: required, description, ip_kind: ipKind });
    setSaving(false);
  };

  // The Modal (a child, so its effect runs first) puts focus on its Close
  // button; a popup with one job starts at Name instead.
  useEffect(() => {
    if (inDialog) nameRef.current?.focus();
  }, [inDialog]);

  const fields = (
    <>
      <div>
        <label htmlFor={`${id}-name`} className={LABEL}>Name</label>
        <input
          ref={nameRef}
          id={`${id}-name`}
          value={name}
          maxLength={200}
          onChange={(e) => { setName(e.target.value); setNameError(null); }}
          aria-invalid={nameError ? true : undefined}
          aria-describedby={nameError ? `${id}-name-error` : undefined}
          className={fieldClasses(Boolean(nameError))}
        />
        {nameError && <p id={`${id}-name-error`} className="mt-1.5 text-small text-accent">{nameError}</p>}
      </div>
      <fieldset>
        <legend className={LABEL}>Label</legend>
        <div className="flex flex-wrap gap-4 text-small text-ink">
          <label className="flex items-center gap-2">
            <input type="radio" name={`${id}-label`} checked={required} onChange={() => setRequired(true)}
                   className="accent-accent" />
            Required
          </label>
          <label className="flex items-center gap-2">
            <input type="radio" name={`${id}-label`} checked={!required} onChange={() => setRequired(false)}
                   className="accent-accent" />
            Optional
          </label>
        </div>
      </fieldset>
      <div>
        <label htmlFor={`${id}-description`} className={LABEL}>Description</label>
        <p className="mb-2 text-label text-ink-quiet">Plain text: line breaks are kept and web links become clickable.</p>
        <textarea
          id={`${id}-description`}
          value={description}
          maxLength={MAX_DESCRIPTION}
          onChange={(e) => setDescription(e.target.value)}
          rows={3}
          className={fieldClasses(false)}
        />
      </div>
      {/* IR-1356: an IP document gets a status ITSO sets on each paper, and once
          Filed or Approved its kind becomes the paper's public IP label. */}
      <div>
        <label htmlFor={`${id}-ip-kind`} className={LABEL}>IP document</label>
        <p id={`${id}-ip-kind-hint`} className="mb-2 text-label text-ink-quiet">
          For an IP document, choose its kind: ITSO then records where its application stands.
        </p>
        <select
          id={`${id}-ip-kind`}
          value={ipKind}
          aria-describedby={`${id}-ip-kind-hint`}
          onChange={(e) => setIpKind(e.target.value as IpKind | "")}
          className={fieldClasses(false)}
        >
          <option value="">Not an IP document</option>
          {Object.entries(IP_KIND_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>
    </>
  );

  if (dialog) {
    return (
      <Modal
        open
        title={title}
        size="md"
        // A save already sent can't be taken back, so the popup waits for it.
        onClose={saving ? () => undefined : onCancel}
        footer={
          <div className="flex flex-col-reverse gap-2 sm:flex-row sm:items-center sm:justify-end">
            <Button type="button" variant="outline" onClick={onCancel} disabled={saving}>Cancel</Button>
            <Button type="submit" form={`${id}-form`} loading={saving}>{submitLabel}</Button>
          </div>
        }
      >
        {dialog.problem && <p role="alert" className={cn(WARNING_NOTICE, "mb-4")}>{dialog.problem}</p>}
        <form id={`${id}-form`} onSubmit={(e) => void submit(e)} className="space-y-3">
          {fields}
        </form>
      </Modal>
    );
  }

  return (
    <form onSubmit={(e) => void submit(e)} aria-labelledby={`${id}-title`} className="space-y-3">
      <h3 id={`${id}-title`} className="text-small font-semibold text-ink">{title}</h3>
      {fields}
      <div className="flex flex-wrap gap-3">
        <Button type="submit" loading={saving}>{submitLabel}</Button>
        <Button type="button" variant="ghost" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  );
}

function DescriptionOnlyForm({
  initial, label, onSave, onCancel,
}: {
  initial: string;
  label: string;
  onSave: (text: string) => Promise<void>;
  onCancel: () => void;
}) {
  const id = useId();
  const [text, setText] = useState(initial);
  const [saving, setSaving] = useState(false);

  return (
    <form
      onSubmit={async (e) => { e.preventDefault(); setSaving(true); await onSave(text); setSaving(false); }}
      className="space-y-2"
    >
      <label htmlFor={id} className={LABEL}>{label}</label>
      <textarea
        id={id}
        value={text}
        maxLength={MAX_DESCRIPTION}
        onChange={(e) => setText(e.target.value)}
        rows={3}
        className={fieldClasses(false)}
      />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" size="sm" loading={saving}>Save</Button>
        <Button type="button" variant="ghost" size="sm" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  );
}
