import { useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";

import { recordsApi } from "@/api/records";
import { unilinkApi } from "@/api/unilink";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { LoadMore } from "@/components/shared/LoadMore";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { COLOUR_TRANSITION, FOCUS_RING } from "@/components/ui/interaction";
import { Skeleton } from "@/components/ui/Skeleton";
import { useApiRead } from "@/hooks/useApiRead";
import { useFocusRefresh } from "@/hooks/useFocusRefresh";
import { pageParam, toPage, usePagedRead } from "@/hooks/usePagedRead";
import { submissionPath } from "@/lib/access";
import { fieldError } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import { cn, formatDate } from "@/lib/utils";
import type { MyResearchItem } from "@/types/records";
import type { SubmissionRow } from "@/types/unilink";

import { DeleteSubmission } from "./DeleteSubmission";
import { notOpenSteps, stateLabel, submissionName } from "./words";

const STATE_TONE = { queued: "warning", extracting: "warning", matching: "warning", done: "success", failed: "neutral" } as const;

interface Refusal { message: string; steps: string[]; canType: boolean }

export function refusalOf(err: unknown): Refusal {
  const data = (err as { response?: { data?: { reasons?: unknown } } } | null)?.response?.data;
  const reasons = Array.isArray(data?.reasons) ? data.reasons.map(String) : [];
  return {
    message: fieldError(err, "proposal") ?? failureMessage(err, { lead: "The search didn't start." }),
    steps: notOpenSteps(reasons),
    // Typing an idea under IP protection would send out what ITSO is still holding back.
    canType: reasons.length > 0 && !reasons.includes("unreleased_ip"),
  };
}

/** Your proposals: those in IRIS, then those added here. Each kind looks like itself. */
export function ProposalList() {
  const searches = usePagedRead(
    (page, signal) => unilinkApi.list({ signal, params: pageParam(page) }).then(({ data }) => toPage(data)), []);
  useFocusRefresh(searches.refresh, searches.status === "ready");
  const mine = useApiRead(async () => {
    const { data } = await recordsApi.mine();
    if (!Array.isArray(data)) throw new Error("Not a list of papers");
    return data.filter((item) => item.record_type_name === "Proposal");
  }, []);

  const rows = searches.status === "ready" ? searches.rows : [];
  // Newest first, so the first search of a proposal is its latest.
  const searchOf = (id: number) => rows.find((row) => row.proposal?.id === id);
  const typed = rows.filter((row) => !row.proposal);

  return (
    <div className="space-y-6">
      <Group id="unilink-iris" icon="fa-building-columns" title="Submitted in IRIS"
        note="Proposals in IRIS's review. Other teams can find them once they're open. Find teams sends the title and abstract to an outside AI service.">
        {mine.status === "loading" ? <Skeleton rows={2} label="Loading your proposals…" onRetry={mine.retry} />
          : !mine.data ? <LoadFailedAlert message={failureMessage(mine.error, { lead: "Your proposals didn't load." })} onRetry={mine.retry} />
          : mine.data.length === 0 ? <Empty>None yet. Proposals you submit in IRIS appear here.</Empty>
          : (
            <ul aria-labelledby="unilink-iris" className="space-y-2">
              {mine.data.map((proposal) => <IrisRow key={proposal.id} proposal={proposal} search={searchOf(proposal.id)} />)}
            </ul>
          )}
      </Group>
      <Group id="unilink-typed" icon="fa-lock" title="Private drafts"
        note="Typed or uploaded here only to search with. Only you can see them, and other teams can't find them.">
        {searches.status === "loading" ? <Skeleton rows={2} label="Loading your proposals…" onRetry={searches.retry} />
          : searches.status !== "ready" ? <LoadFailedAlert message={failureMessage(searches.error, { lead: "Your proposals didn't load." })} onRetry={searches.retry} />
          : typed.length === 0 ? <Empty>None yet. A proposal you add is kept here until you delete it.</Empty>
          : (
            <ul aria-labelledby="unilink-typed" className="space-y-2">
              {typed.map((item) => (
                <Card key={item.id} kind="typed">
                  <Title to={submissionPath(item.id)}>{submissionName(item)}</Title>
                  <Meta><Kind iris={false} /><State row={item} />{formatDate(item.created_at)}</Meta>
                  <Aside><DeleteSubmission item={item} iconOnly onDeleted={searches.refresh} /></Aside>
                </Card>
              ))}
            </ul>
          )}
        {searches.status === "ready" && (
          <LoadMore className="mt-3" hasMore={searches.hasMore} error={searches.moreError} loading={searches.loadingMore} onLoadMore={searches.loadMore} />
        )}
      </Group>
    </div>
  );
}

function IrisRow({ proposal, search }: { proposal: MyResearchItem; search?: SubmissionRow }) {
  const navigate = useNavigate();
  const [starting, setStarting] = useState(false);
  const [refusal, setRefusal] = useState<Refusal | null>(null);
  const start = async () => {
    setStarting(true);
    setRefusal(null);
    try {
      const { data } = await unilinkApi.submit({ proposal: proposal.id });
      navigate(submissionPath(data.id));
    } catch (error) {
      setRefusal(refusalOf(error));
      setStarting(false);
    }
  };
  return (
    <Card kind="iris">
      {search ? <Title to={submissionPath(search.id)}>{proposal.title}</Title> : <p className="break-words text-body font-medium text-ink">{proposal.title}</p>}
      <Meta><Kind iris />{search && <State row={search} />}{proposal.workflow_state_label}</Meta>
      <Aside>
        <Link to={`/records/${proposal.id}`} aria-label={`Edit ${proposal.title} in IRIS`} title="Edit in IRIS"
          className={cn("flex h-9 w-9 items-center justify-center rounded-control text-ink-quiet hover:bg-selected hover:text-ink touch:h-11 touch:w-11", COLOUR_TRANSITION, FOCUS_RING)}>
          <i className="fas fa-pen text-small" aria-hidden />
        </Link>
      </Aside>
      {!search && (
        <div className="col-span-full mt-1 pl-12">
          <Button type="button" variant="outline" size="sm" loading={starting} onClick={() => void start()}
            aria-label={`Find teams for ${proposal.title}`}>
            {starting ? "Starting…" : "Find teams"}
          </Button>
        </div>
      )}
      {refusal && (
        <div role="alert" className="col-span-full mt-2 pl-12 text-small text-ink">
          <p className="flex items-start gap-1.5 font-semibold text-attention">
            <i className="fas fa-circle-exclamation mt-1" aria-hidden />{refusal.message}
          </p>
          {refusal.steps.length > 0 && <ul className="mt-1 list-disc space-y-1 pl-5">{refusal.steps.map((step) => <li key={step}>{step}</li>)}</ul>}
          {refusal.canType && <p className="mt-1">To try sooner, upload its PDF or type it.</p>}
        </div>
      )}
    </Card>
  );
}

function Group({ id, icon, title, note, children }: { id: string; icon: string; title: string; note: string; children: ReactNode }) {
  return (
    <section aria-labelledby={id}>
      <h3 id={id} className="flex items-center gap-2 text-small font-semibold text-ink">
        <i className={`fas ${icon} text-2xs`} aria-hidden />{title}
      </h3>
      <p className="mb-3 mt-0.5 text-small text-ink-quiet">{note}</p>
      {children}
    </section>
  );
}

/** An IRIS proposal carries the brand's mark; one added here stays plain. */
function Card({ kind, children }: { kind: "iris" | "typed"; children: ReactNode }) {
  return (
    <li className={cn("grid grid-cols-[2.25rem_minmax(0,1fr)_auto] gap-x-3 rounded-card border bg-surface p-3", COLOUR_TRANSITION,
      kind === "iris" ? "border-accent/30 hover:border-accent/60" : "border-divider hover:border-field")}>
      <span aria-hidden className={cn("row-span-2 flex h-9 w-9 items-center justify-center rounded-control",
        kind === "iris" ? "bg-accent/10 text-accent" : "bg-disabled-surface text-ink-quiet")}>
        <i className={`fas ${kind === "iris" ? "fa-building-columns" : "fa-lock"} text-small`} />
      </span>
      {children}
    </li>
  );
}

function Title({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className={cn("col-start-2 break-words rounded-control text-body font-medium text-ink hover:text-accent", COLOUR_TRANSITION, FOCUS_RING)}>
      {children}
    </Link>
  );
}

function Meta({ children }: { children: ReactNode }) {
  return <p className="col-start-2 mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-small text-ink-quiet">{children}</p>;
}

function Aside({ children }: { children: ReactNode }) {
  return <div className="col-start-3 row-span-2 row-start-1 -mr-1 -mt-1">{children}</div>;
}

function State({ row }: { row: SubmissionRow }) {
  return <Badge variant={STATE_TONE[row.state]}>{stateLabel(row.state)}</Badge>;
}

/** Who can see it, said on every card. */
function Kind({ iris }: { iris: boolean }) {
  return (
    <span className={cn("inline-flex items-center gap-1 text-2xs font-semibold", iris ? "text-accent" : "text-ink-quiet")}>
      <i className={`fas ${iris ? "fa-building-columns" : "fa-lock"} text-label`} aria-hidden />{iris ? "In IRIS" : "Private"}
    </span>
  );
}

function Empty({ children }: { children: ReactNode }) {
  return <p className="text-body text-ink-quiet">{children}</p>;
}
