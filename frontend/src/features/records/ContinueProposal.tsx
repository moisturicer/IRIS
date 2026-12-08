import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { recordsApi } from "@/api/records";
import { PILL_SECONDARY } from "@/components/ui/pillStyles";
import { FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import { describeFailure } from "@/features/publish/draft";
import { usePublishHref } from "@/features/publish/publishLink";
import type { ContinuationDraft, RecordType } from "@/types/records";

/** Shown until the list arrives: the two defaults a Proposal has always continued as. */
const DEFAULT_TYPES = ["Thesis / Research", "Project"];
/** "Thesis / Research" reads "Thesis" on its button, as it always has. */
const buttonLabel = (name: string) => (name === "Thesis / Research" ? "Thesis" : name);

/**
 * Choose a continuation type, then edit the ordinary child draft in Publish,
 * over this page (IR-1258). Once a continuation is started and not yet
 * submitted, `started` replaces the buttons (IR-1389): its creator resumes the
 * draft, and a co-owner, who cannot open someone else's draft, is told who
 * started it.
 */
export function ContinueProposal({ recordId, started = null }: { recordId: number; started?: ContinuationDraft | null }) {
  const navigate = useNavigate();
  const publishHref = usePublishHref();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Any type but a Proposal, RDCO's own included, and never a retired one (IR-1380).
  const [types, setTypes] = useState<RecordType[] | null>(null);

  useEffect(() => {
    if (started) return;
    let live = true;
    // A failed read keeps the two defaults on screen: continuing still works.
    Promise.resolve().then(() => recordsApi.recordTypes())
      .then(({ data }) => { if (live) setTypes(data.results); })
      .catch(() => undefined);
    return () => { live = false; };
  }, [started]);

  if (started) {
    const type = started.record_type_name ?? "continuation";
    return started.draft_id != null ? (
      <button type="button" className={cn(PILL_SECONDARY, FOCUS_RING)}
        onClick={() => navigate(publishHref(started.draft_id as number))}>
        Resume your {type} draft
      </button>
    ) : (
      <p className="text-small text-ink-quiet">
        {started.started_by ?? "A co-owner"} started a {type} draft from this proposal.
      </p>
    );
  }

  async function continueAs(name: string) {
    setBusy(true);
    setError(null);
    try {
      const { data: types } = await recordsApi.recordTypes();
      const type = types.results.find((item) => item.name === name);
      if (!type) throw new Error("Continuation type unavailable");
      const { data: child } = await recordsApi.continueAs(recordId, type.id);
      navigate(publishHref(child.id));
    } catch (failure) {
      setError(describeFailure(failure, "Could not continue this proposal. Try again.").message);
      setBusy(false);
    }
  }

  return <div className="flex flex-wrap items-center gap-2" aria-busy={busy}>
    {(types ? types.filter((t) => t.name !== "Proposal" && !t.retired).map((t) => t.name) : DEFAULT_TYPES).map((name) => (
      <button key={name} type="button" disabled={busy}
        className={cn(PILL_SECONDARY, FOCUS_RING)} onClick={() => void continueAs(name)}>
        Continue as {buttonLabel(name)}
      </button>
    ))}
    {busy && <span role="status">Creating your draft…</span>}
    {error && <p role="alert" className="text-small text-accent">{error}</p>}
  </div>;
}
