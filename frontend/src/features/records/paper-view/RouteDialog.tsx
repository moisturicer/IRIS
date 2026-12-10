import { useEffect, useId, useState, type FormEvent } from "react";

import { recordsApi } from "@/api/records";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { Button, Modal, Skeleton } from "@/components/ui";
import { CHECKBOX, LABEL, LOAD_ERROR, fieldClasses } from "@/components/ui/fieldClasses";
import { errorDetail } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import { joinLabels } from "@/lib/utils";
import type { Party, RouteOptions, RouteRequest } from "@/types/records";

interface RouteDialogProps {
  recordId: number;
  /** *Accept & send* (the Adviser) or a request to another office (an office seat holder). */
  mode: "accept" | "route";
  onClose: () => void;
  /** Routed: the offices it went to, for the bar to announce. */
  onRouted: (officeLabels: string[]) => void;
  /**
   * Sends the choice another way: *Finish review*'s Accept & send
   * goes through `finish-review/`, so the reviewer's drafts go with it
   * (IR-875). Absent, the dialog posts to the routing endpoints itself.
   */
  send?: (body: RouteRequest) => Promise<unknown>;
  /** The reason to start from: Finish review's summary. */
  initialReason?: string;
}

/** What the reviewer chose for one office: ticked, and whom (if anyone) to nominate. */
interface Choice {
  ticked: boolean;
  nominees: number[];
}

/** Where the Adviser sends it (ADR-078 §1): the offices, or straight to RDCO. */
type AcceptPath = "offices" | "rdco";

/**
 * Accept & send, or request another office's review (ADR-047 §1–§3, ADR-078).
 *
 * The offices, their members and the author's hints come from the server
 * (`route-options`), which also decides who may route at all. The Adviser
 * first chooses a path: the specialist offices that need to review it, or
 * straight to RDCO. Never both, and nothing is chosen for them (IR-1413): RDCO
 * reviews last, once every office has cleared it. An office's request ticks
 * nothing, even where the author flagged an office. An office that already
 * holds the record can only gain a nominee, so its picker has no "leave in pool".
 *
 * Adding a colleague from your own office is a different act (ADR-032 §4) and
 * is not here.
 */
export function RouteDialog({ recordId, mode, onClose, onRouted, send, initialReason = "" }: RouteDialogProps) {
  const ids = useId();
  const [options, setOptions] = useState<RouteOptions | null>(null);
  const [loadFailed, setLoadFailed] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [choices, setChoices] = useState<Partial<Record<Party, Choice>>>({});
  const [path, setPath] = useState<AcceptPath | null>(null);
  const [reason, setReason] = useState(initialReason);
  const [error, setError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoadFailed(null);
    recordsApi
      .routeOptions(recordId)
      .then(({ data }) => {
        if (cancelled) return;
        setOptions(data);
      })
      .catch((err) => {
        if (!cancelled) setLoadFailed(failureMessage(err, { lead: "The offices could not be loaded." }));
      });
    return () => {
      cancelled = true;
    };
  }, [recordId, attempt]);

  const accepting = mode === "accept";
  const title = accepting ? "Accept & send" : "Request review";
  const choiceFor = (party: Party): Choice => choices[party] ?? { ticked: false, nominees: [] };
  const setChoice = (party: Party, change: Partial<Choice>) =>
    setChoices((prev) => ({ ...prev, [party]: { ...choiceFor(party), ...change } }));

  const targets = options?.targets ?? [];
  const rdcoTarget = accepting ? targets.find((t) => t.party === "rdco") : undefined;
  const officeTargets = accepting ? targets.filter((t) => t.party !== "rdco") : targets;
  // The Adviser's path decides what is sent: RDCO alone, or the offices ticked.
  const ticked = !accepting
    ? targets.filter((t) => choiceFor(t.party).ticked)
    : path === "rdco"
      ? (rdcoTarget ? [rdcoTarget] : [])
      : path === "offices"
        ? officeTargets.filter((t) => choiceFor(t.party).ticked)
        : [];
  // An office already reviewing it gains only a nominee: one must be named.
  const missingNominee = ticked.some((t) => t.already_holds && !choiceFor(t.party).nominees.length);
  const ready = ticked.length > 0 && reason.trim() !== "" && !missingNominee;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!ready || sending) return;
    setError(null);
    setSending(true);
    const body: RouteRequest = {
      reason: reason.trim(),
      to: ticked.map((t) => {
        const nominees = choiceFor(t.party).nominees;
        return nominees.length ? { party: t.party, nominees } : { party: t.party };
      }),
    };
    try {
      await (send ? send(body) : accepting ? recordsApi.acceptAndRoute(recordId, body) : recordsApi.route(recordId, body));
      onRouted(ticked.map((t) => t.label));
    } catch (err) {
      // The typed reason and choices stay, so the router fixes and resends.
      setError(errorDetail(err, "The record could not be routed. Please try again."));
    } finally {
      setSending(false);
    }
  };

  /**
   * One target: an office the router may tick, or (`checkbox` false) the
   * Adviser's RDCO path, where only who at RDCO is left to choose.
   */
  const renderTarget = (target: RouteOptions["targets"][number], checkbox: boolean) => {
    const choice = checkbox ? choiceFor(target.party) : { ...choiceFor(target.party), ticked: true };
    const checkId = `${ids}-${target.party}`;
    const pickId = `${checkId}-nominee`;
    const hintId = `${checkId}-hint`;
    // Already reviewing: routing there only adds someone, so a
    // reviewer must be chosen -- and the dialog says so.
    const needsNominee = choice.ticked && target.already_holds && !choice.nominees.length;
    return (
      <li key={target.party} className="rounded-control border border-divider/70 px-3 py-2.5">
        <div className="flex items-start gap-2.5">
          {checkbox && (
            <input
              id={checkId}
              type="checkbox"
              className={`${CHECKBOX} mt-0.5`}
              checked={choice.ticked}
              onChange={(e) => setChoice(target.party, { ticked: e.target.checked })}
              aria-describedby={target.author_hint ? hintId : undefined}
            />
          )}
          <div className="min-w-0">
            <label htmlFor={checkbox ? checkId : undefined} className="text-body font-medium text-ink">
              {target.label}
              {/* A real space, not only a margin: the checkbox's accessible
                  name must read "ITSO already reviewing", not run together. */}
              {target.already_holds && " "}
              {target.already_holds && (
                <span className="ml-1 text-small font-normal text-ink-quiet">
                  already reviewing
                </span>
              )}
            </label>
            {target.author_hint && (
              <p id={hintId} className="mt-0.5 text-small text-ink-quiet">
                <i className="fas fa-flag mr-1.5 text-label" aria-hidden />
                {target.author_hint}
              </p>
            )}
          </div>
        </div>

        {choice.ticked && (
          <div className={checkbox ? "mt-2.5 pl-6" : "mt-2.5"}>
            <p className={LABEL}>
              {target.already_holds ? `Add officers to ${target.label}'s review` : `Who at ${target.label}?`}
            </p>
            <fieldset id={pickId} aria-label={`Officers at ${target.label}`}
              aria-describedby={needsNominee ? `${pickId}-why` : undefined} className="space-y-2">
              {target.members.map((m) => (
                <label key={m.id} className="flex items-center gap-2 text-small">
                  <input type="checkbox" className={CHECKBOX} checked={choice.nominees.includes(m.id)}
                    onChange={(e) => setChoice(target.party, { nominees: e.target.checked
                      ? [...choice.nominees, m.id] : choice.nominees.filter((id) => id !== m.id) })} />
                  {m.name}
                </label>
              ))}
            </fieldset>
            {needsNominee ? (
              <p id={`${pickId}-why`} className="mt-1 text-small text-accent">
                {target.label} already has this record. Choose someone to add.
              </p>
            ) : (
              <p className="mt-1 text-small text-ink-quiet">
                {choice.nominees.length
                  ? `${joinLabels(target.members.filter((m) => choice.nominees.includes(m.id)).map((m) => m.name))} ${choice.nominees.length > 1 ? "are" : "is"} asked directly and told now.`
                  : `Nobody picked: it goes to ${target.label}'s pool, and anyone there can claim it.`}
              </p>
            )}
          </div>
        )}
      </li>
    );
  };

  const formId = `${ids}-form`;

  return (
    <Modal
      open
      onClose={sending ? () => {} : onClose}
      title={title}
      sheet
      footer={
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose} disabled={sending}>
            Cancel
          </Button>
          <Button type="submit" form={formId} disabled={!ready} loading={sending}>
            {accepting ? "Accept & send" : "Send request"}
          </Button>
        </div>
      }
    >
      <form id={formId} onSubmit={submit} noValidate className="space-y-5">
        <p className="text-body text-ink-quiet leading-relaxed">
          {accepting
            ? "This accepts the work at your stage. Send it to the offices that need to review it, or straight to RDCO. RDCO reviews last and decides; only RDCO publishes."
            : "Ask another office, as a whole or specific officers in it. Your own review carries on."}
        </p>

        {loadFailed ? (
          <LoadFailedAlert message={loadFailed} onRetry={() => setAttempt((n) => n + 1)} />
        ) : options == null ? (
          <Skeleton rows={3} label="Loading the offices…" onRetry={() => setAttempt((n) => n + 1)} />
        ) : (
          <>
            {accepting && (
              <fieldset>
                <legend className={LABEL}>Where does it go next?</legend>
                <div className="space-y-2">
                  {([
                    ["offices", "To the offices that need to review it",
                      "ITSO, IERC or KTTO. RDCO gets it once every office you choose has cleared it."],
                    ["rdco", "Straight to RDCO",
                      "No office needs to review it. RDCO decides, and can still ask an office."],
                  ] as const).map(([value, label, help]) => (
                    <label key={value} className="flex items-start gap-2.5 rounded-control border border-divider/70 px-3 py-2.5">
                      <input type="radio" name={`${ids}-path`} value={value} className="mt-1 h-4 w-4 shrink-0 cursor-pointer accent-accent"
                        checked={path === value} onChange={() => setPath(value)}
                        aria-describedby={`${ids}-path-${value}`} />
                      <span className="min-w-0">
                        <span className="text-body font-medium text-ink">{label}</span>
                        <span id={`${ids}-path-${value}`} className="mt-0.5 block text-small text-ink-quiet">{help}</span>
                      </span>
                    </label>
                  ))}
                </div>
              </fieldset>
            )}

            {(!accepting || path === "offices") && (
              <fieldset>
                <legend className={LABEL}>Offices</legend>
                <ul className="space-y-3">
                  {officeTargets.map((target) => renderTarget(target, true))}
                </ul>
              </fieldset>
            )}

            {accepting && path === "rdco" && rdcoTarget && (
              <ul>{renderTarget(rdcoTarget, false)}</ul>
            )}
          </>
        )}

        {!accepting && !!options?.suggested_offices?.length && <p className="text-small text-ink-quiet">
          The Adviser suggested {joinLabels(options.suggested_offices.map((p) => p.toUpperCase()))}. Only the offices you tick are asked.
        </p>}
        <div>
          <label htmlFor={`${ids}-reason`} className={LABEL}>
            Why? (required)
          </label>
          <textarea
            id={`${ids}-reason`}
            required
            rows={3}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            aria-describedby={`${ids}-reason-help`}
            placeholder="What should they look at? Point to the section."
            className={fieldClasses(false)}
          />
          <p id={`${ids}-reason-help`} className="mt-1 text-small text-ink-quiet">
            {accepting && path === "rdco" ? "RDCO sees this with the record." : "The offices see this with the record."}
          </p>
        </div>

        {error && (
          <p role="alert" className={LOAD_ERROR}>
            <i className="fas fa-circle-exclamation mt-0.5" aria-hidden />
            {error}
          </p>
        )}
      </form>
    </Modal>
  );
}
