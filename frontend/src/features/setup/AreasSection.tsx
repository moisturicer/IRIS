/**
 * Setup's Areas section (IR-1397, ADR-050 amendment 2026-12-08). An Area is
 * the topic a paper, a Call and a reader's interests are tagged with, one list
 * shared by Publish, Calls & Conferences, Discover, For You and Ask IRIS.
 *
 * RDCO adds an Area, renames one (the new name shows everywhere it is used),
 * and retires or restores one. A retired Area leaves every picker; papers and
 * Calls that already carry it keep it. Each row says how many papers and Calls
 * carry the Area, so RDCO sees what a change touches.
 *
 *   GET   /documents/setup/areas/
 *   POST  /documents/setup/areas/        {name}
 *   PATCH /documents/setup/areas/<id>/   {name?, retired?}
 */
import { useEffect, useId, useState, type FormEvent } from "react";

import { setupApi, type SetupArea } from "@/api/setup";
import { InterruptedState } from "@/components/shared/InterruptedState";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { fieldClasses, LABEL, WARNING_NOTICE } from "@/components/ui/fieldClasses";
import { Spinner } from "@/components/ui/Spinner";
import { useApiRead } from "@/hooks/useApiRead";
import { errorDetail } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import { cn } from "@/lib/utils";

/** Only a list of Areas is usable; anything else is a failed read (CODING_STANDARDS F1). */
function isAreaList(data: unknown): data is SetupArea[] {
  return Array.isArray(data) && data.every((a) => a && typeof a.id === "number" && typeof a.name === "string");
}

const plural = (n: number, one: string) => `${n} ${one}${n === 1 ? "" : "s"}`;
const usage = (area: SetupArea) => `${plural(area.papers, "paper")} · ${plural(area.calls, "Call")}`;

type Outcome = { kind: "done" | "failed"; text: string } | null;

export default function AreasSection() {
  const read = useApiRead((signal) => setupApi.areas({ signal }).then((r) => r.data), []);
  const [areas, setAreas] = useState<SetupArea[] | null>(null);
  const [outcome, setOutcome] = useState<Outcome>(null);
  const [renaming, setRenaming] = useState<SetupArea | null>(null);
  useEffect(() => {
    if (read.status === "ready" && isAreaList(read.data)) setAreas(read.data);
  }, [read.status, read.data]);

  const reload = async () => {
    const { data } = await setupApi.areas();
    setAreas(data);
  };

  const add = async (name: string): Promise<string | null> => {
    setOutcome(null);
    try {
      const { data } = await setupApi.addArea(name);
      await reload();
      setOutcome({ kind: "done", text: `${data.name} is added. It can be chosen on papers, Calls and interests.` });
      return null;
    } catch (err) {
      return errorDetail(err, "The Area wasn't added. Try again.");
    }
  };

  const setRetired = async (area: SetupArea, retired: boolean) => {
    setOutcome(null);
    try {
      await setupApi.changeArea(area.id, { retired });
      await reload();
      setOutcome({
        kind: "done",
        text: retired
          ? `${area.name} is retired. It can't be chosen anymore; papers and Calls that have it keep it.`
          : `${area.name} is restored and can be chosen again.`,
      });
    } catch (err) {
      setOutcome({ kind: "failed", text: errorDetail(err, "The Area wasn't changed. Try again.") });
    }
  };

  if (!areas) {
    if (read.status === "interrupted") return <InterruptedState what="the Areas" onRetry={read.retry} framed />;
    if (read.status === "failed" || read.status === "ready") {
      return <LoadFailedAlert message={failureMessage(read.error, { lead: "The Areas didn't load." })} onRetry={read.retry} />;
    }
    return (
      <p role="status" className="flex items-center gap-2 text-small text-ink-quiet">
        <Spinner size="sm" />
        Loading Areas…
      </p>
    );
  }

  const active = areas.filter((a) => !a.retired);
  const retired = areas.filter((a) => a.retired);

  return (
    <div className="max-w-3xl space-y-8">
      <p className="text-small text-ink-quiet">
        Areas are the topics papers, Calls & Conferences and readers&apos; interests are tagged with. A new name
        shows everywhere the Area is used. Retiring one takes it off every list people choose from; papers and
        Calls that already have it keep it.
      </p>
      <div aria-live="polite">
        {outcome && (outcome.kind === "done"
          ? (
            <p role="status" className="flex items-start gap-2 text-small text-ink-quiet">
              <i className="fas fa-check mt-1 text-ink" aria-hidden />
              <span>{outcome.text}</span>
            </p>
          )
          : <p role="alert" className={WARNING_NOTICE}>{outcome.text}</p>)}
      </div>

      <AddArea onAdd={add} />

      <AreaList title="In use" areas={active} empty="No Areas yet. Add the first one above.">
        {(area) => (
          <>
            <Button type="button" variant="outline" size="sm" aria-label={`Rename ${area.name}`}
              onClick={() => { setOutcome(null); setRenaming(area); }}>
              Rename
            </Button>
            <Button type="button" variant="outline" size="sm" aria-label={`Retire ${area.name}`}
              onClick={() => void setRetired(area, true)}>
              Retire
            </Button>
          </>
        )}
      </AreaList>

      {retired.length > 0 && (
        <AreaList title="Retired" areas={retired} empty="">
          {(area) => (
            <Button type="button" variant="outline" size="sm" aria-label={`Restore ${area.name}`}
              onClick={() => void setRetired(area, false)}>
              Restore
            </Button>
          )}
        </AreaList>
      )}

      {renaming && (
        <RenameArea
          area={renaming}
          onClose={() => setRenaming(null)}
          onDone={async (renamed) => {
            setRenaming(null);
            await reload();
            setOutcome({ kind: "done", text: `${renaming.name} is now ${renamed.name}, everywhere it is used.` });
          }}
        />
      )}
    </div>
  );
}

function AreaList({
  title, areas, empty, children,
}: {
  title: string;
  areas: SetupArea[];
  empty: string;
  children: (area: SetupArea) => React.ReactNode;
}) {
  const headingId = useId();
  return (
    <section aria-labelledby={headingId}>
      <h2 id={headingId} className="font-display text-section font-semibold text-ink">{title}</h2>
      {areas.length === 0 ? (
        <p className="mt-2 text-small text-ink-quiet">{empty}</p>
      ) : (
        <ul className="mt-3 divide-y divide-divider rounded-card border border-divider bg-surface">
          {areas.map((area) => (
            <li key={area.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-ink [overflow-wrap:anywhere]">{area.name}</p>
                <p className="text-xs text-ink-quiet">{usage(area)}</p>
              </div>
              <div className="flex gap-2">{children(area)}</div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function AddArea({ onAdd }: { onAdd: (name: string) => Promise<string | null> }) {
  const id = useId();
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!name.trim()) {
      setProblem("Give the Area a name.");
      return;
    }
    setBusy(true);
    const refused = await onAdd(name.trim());
    setBusy(false);
    setProblem(refused);
    if (!refused) setName("");
  };

  return (
    <form onSubmit={(e) => void submit(e)} className="space-y-2" noValidate>
      <label htmlFor={id} className={LABEL}>New Area</label>
      <div className="flex flex-wrap gap-2">
        <input
          id={id}
          value={name}
          maxLength={200}
          onChange={(e) => setName(e.target.value)}
          aria-invalid={Boolean(problem) || undefined}
          aria-describedby={problem ? `${id}-problem` : undefined}
          className={cn(fieldClasses(Boolean(problem)), "max-w-sm")}
        />
        <Button type="submit" variant="outline" loading={busy}>Add Area</Button>
      </div>
      {problem && <p id={`${id}-problem`} role="alert" className="text-small text-accent">{problem}</p>}
    </form>
  );
}

function RenameArea({
  area, onClose, onDone,
}: {
  area: SetupArea;
  onClose: () => void;
  onDone: (renamed: SetupArea) => void | Promise<void>;
}) {
  const id = useId();
  const [name, setName] = useState(area.name);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!name.trim()) {
      setProblem("Give the Area a name.");
      return;
    }
    setBusy(true);
    try {
      const { data } = await setupApi.changeArea(area.id, { name: name.trim() });
      await onDone(data);
    } catch (err) {
      setProblem(errorDetail(err, "The Area wasn't renamed. Try again."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open onClose={onClose} title={`Rename ${area.name}`} size="sm" describedBy={`${id}-intro`}>
      <form onSubmit={(e) => void submit(e)} className="space-y-4" noValidate>
        <p id={`${id}-intro`} className="text-small text-ink-quiet">
          The new name shows on every paper, Call and interest that has this Area: {usage(area)}.
        </p>
        <div className="space-y-1">
          <label htmlFor={id} className={LABEL}>Name</label>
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
        </div>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          <Button type="submit" loading={busy}>Rename</Button>
        </div>
      </form>
    </Modal>
  );
}
