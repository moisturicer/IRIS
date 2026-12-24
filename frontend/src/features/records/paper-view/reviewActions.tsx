/**
 * The Review section's actions (IR-412). Adding an action is adding an entry to `REVIEW_ACTIONS`: the bar shows
 * one button per granted entry. A `dialog` action collects something first and survives a stale record (IR-270);
 * a `terminal` one asks through `ConfirmDialog`, then calls `run`. `blockedReason` keeps a granted action disabled.
 */
import type { ComponentType } from "react";

import { recordsApi } from "@/api/records";
import { joinLabels } from "@/lib/utils";
import { RequestDocumentDialog } from "@/features/document-requests/RequestDocumentDialog";
import type { Capability } from "@/features/records/capabilities";
import { OPEN_SEAT_STATES, type Party, type RecordDetail } from "@/types/records";

import { AddReviewerDialog } from "./AddReviewerDialog";
import { DecisionDialog } from "./DecisionDialog";
import { RequestRevisionDialog } from "./RequestRevisionDialog";
import { RouteDialog } from "./RouteDialog";

export interface ReviewActionDialogProps {
  record: RecordDetail;
  /** Closed with nothing done. */
  onClose: () => void;
  /** Done: `outcome` is announced, and the page re-reads the record. */
  onDone: (outcome: string) => void;
}

interface ReviewActionBase {
  /** Offered exactly when the capabilities adapter grants this. */
  capability: Capability;
  /** The button's words: the act, as a verb. */
  label: string;
  /** A Font Awesome glyph beside the label. */
  icon: string;
  /** Why a granted action cannot be taken yet, or null when it can. */
  blockedReason?: (record: RecordDetail) => string | null;
}

export interface DialogReviewAction extends ReviewActionBase {
  kind: "dialog";
  Dialog: ComponentType<ReviewActionDialogProps>;
}

export interface TerminalReviewAction extends ReviewActionBase {
  kind: "terminal";
  confirm: {
    title: string;
    /** What follows, stated plainly, before anyone commits to it. */
    consequence: string;
    confirmLabel: string;
    /** Destructive (a rejection): the danger glyph and the darker maroon. */
    danger?: boolean;
  };
  /** Takes the action; resolves with the outcome to announce. */
  run: (record: RecordDetail) => Promise<string>;
}

export type ReviewAction = DialogReviewAction | TerminalReviewAction;

/** Ask the owner for documents without sending the record back (ADR-022). */
function RequestDocumentAction({ record, onClose, onDone }: ReviewActionDialogProps) {
  return (
    <RequestDocumentDialog
      recordId={record.id}
      parties={record.can_request_document}
      partyLabels={Object.fromEntries(record.current_holders.map((h) => [h.party, h.label]))}
      onClose={onClose}
      onCreated={() => onDone("Documents requested. The owner has been notified.")}
    />
  );
}

/** The Adviser accepts the work and sends it to RDCO (ADR-047). */
function SendToRdcoAction({ record, onClose, onDone }: ReviewActionDialogProps) {
  return (
    <RouteDialog
      recordId={record.id}
      mode="accept"
     
      onClose={onClose}
      onRouted={(offices) => onDone(`Accepted and sent to ${joinLabels(offices)}.`)}
    />
  );
}

/** An office seat holder requests another office; their own review continues (ADR-047 §2–§3). */
function RouteAction({ record, onClose, onDone }: ReviewActionDialogProps) {
  return (
    <RouteDialog
      recordId={record.id}
      mode="route"
      onClose={onClose}
      onRouted={(offices) => onDone(`Requested ${joinLabels(offices)}.`)}
    />
  );
}


/** The parties whose assignment takes an added colleague: the offices, RDCO included. */
const OFFICE_PARTIES: readonly Party[] = ["itso", "ierc", "ktto", "rdco"];

/**
 * The assignment *Add reviewer* adds to: the viewer's oldest open seat on an
 * office, as the server's `add_reviewer` offer reads it (IR-418). RDCO holds
 * no `office_review` block, so the seat, not that block, names it.
 */
export function addReviewerAssignment(record: Pick<RecordDetail, "my_seats">): number | null {
  return addReviewerSeat(record)?.assignment ?? null;
}

/** That seat, whose party is the office a colleague joins (IR-1340 draws the link under it). */
export function addReviewerSeat(record: Pick<RecordDetail, "my_seats">) {
  return record.my_seats.find(
    (s) => OPEN_SEAT_STATES.includes(s.state) && OFFICE_PARTIES.includes(s.party),
  ) ?? null;
}

/** A seat holder brings in a colleague from their own office (ADR-032 §4). */
function AddReviewerAction({ record, onClose, onDone }: ReviewActionDialogProps) {
  const assignment = addReviewerAssignment(record);
  if (assignment == null) return null;
  return (
    <AddReviewerDialog
      assignmentId={assignment}
      onClose={onClose}
      onAdded={(name, office) => onDone(`${name} is now reviewing for ${office}.`)}
    />
  );
}

/** RDCO accepts and publishes the record; only RDCO publishes (ADR-047 §5). */
function AcceptAndPublishAction({ record, onClose, onDone }: ReviewActionDialogProps) {
  return <DecisionDialog record={record} outcome="publish" onClose={onClose} onDone={onDone} />;
}

/** A Proposal's Adviser accepts it: its resting state (ADR-032 §2, IR-271). */
function AcceptProposalAction({ record, onClose, onDone }: ReviewActionDialogProps) {
  return <DecisionDialog record={record} outcome="accept" onClose={onClose} onDone={onDone} />;
}

/** RDCO accepts the record without publishing it (ADR-032 §3, IR-270). */
function KeepUnlistedAction({ record, onClose, onDone }: ReviewActionDialogProps) {
  return <DecisionDialog record={record} outcome="keep_unlisted" onClose={onClose} onDone={onDone} />;
}

/** The Adviser, or RDCO, rejects and archives the record, with a reason (IR-270). */
function RejectAction({ record, onClose, onDone }: ReviewActionDialogProps) {
  return <DecisionDialog record={record} outcome="reject" onClose={onClose} onDone={onDone} />;
}

/** Why nobody may decide yet: an unopened seat, or an open revision request (IR-270). */
const decisionBlocked = (record: RecordDetail) => record.decision?.blocked ?? null;

/** A seat holder asks the owner to revise the record (ADR-032 §5, IR-272). */
function RequestRevisionAction({ record, onClose, onDone }: ReviewActionDialogProps) {
  return <RequestRevisionDialog record={record} onClose={onClose} onDone={onDone} />;
}

/** The viewer's party has asked already: its reviewers may withdraw the request (IR-272). */
async function withdrawRevision(record: RecordDetail): Promise<string> {
  const requestId = record.revision.withdrawable;
  if (requestId == null) throw new Error("There is no revision request to withdraw.");
  await recordsApi.withdrawRevisionRequest(record.id, requestId);
  return "Revision request withdrawn. The owner has been told.";
}


/**
 * The acts *Finish review* takes as verdicts (ADR-032 §7, IR-875). Where
 * `finish_review` is granted they leave the bar for its dialog, so a verdict
 * never strands the reviewer's drafts.
 */
export const VERDICT_CAPABILITIES: readonly Capability[] = [
  "accept_proposal", "accept_publish", "keep_unlisted", "send_to_rdco", "office_review", "request_revision", "reject",
];

/**
 * Order matters: the bar fills its first granted action (IR-271, ADR-078). *Request Revision* and *Request
 * documents* sit beside an office's review, *Reject* is the last dialog, and *Withdraw revision request* replaces
 * the request once the party has asked.
 */
export const REVIEW_ACTIONS: readonly ReviewAction[] = [
  {
    kind: "dialog",
    capability: "accept_proposal",
    label: "Accept…",
    icon: "fa-circle-check",
    blockedReason: decisionBlocked,
    Dialog: AcceptProposalAction,
  },
  {
    kind: "dialog",
    capability: "accept_publish",
    label: "Accept & publish…",
    icon: "fa-circle-check",
    blockedReason: decisionBlocked,
    Dialog: AcceptAndPublishAction,
  },
  {
    kind: "dialog",
    capability: "keep_unlisted",
    label: "Keep unlisted…",
    icon: "fa-eye-slash",
    blockedReason: decisionBlocked,
    Dialog: KeepUnlistedAction,
  },
  {
    kind: "dialog",
    capability: "send_to_rdco",
    label: "Accept & send…",
    icon: "fa-share-from-square",
    // Accepting is a decision: refused while a revision request is open (IR-272).
    blockedReason: (record) => record.revision.decision_blocked,
    Dialog: SendToRdcoAction,
  },
  {
    kind: "dialog",
    capability: "request_revision",
    // The retired review form's words, kept verbatim (ui-ux/16 §4).
    label: "Request Revision…",
    icon: "fa-arrow-rotate-left",
    blockedReason: (record) => record.revision.blocked,
    Dialog: RequestRevisionAction,
  },
  {
    kind: "dialog",
    capability: "request_document",
    label: "Request documents",
    icon: "fa-file-circle-plus",
    Dialog: RequestDocumentAction,
  },
  {
    kind: "dialog",
    capability: "add_reviewer",
    label: "Add reviewer…",
    icon: "fa-user-plus",
    Dialog: AddReviewerAction,
  },
  {
    kind: "dialog",
    capability: "route",
    label: "Request review…",
    icon: "fa-route",
    Dialog: RouteAction,
  },
  {
    kind: "dialog",
    capability: "reject",
    label: "Reject…",
    icon: "fa-ban",
    blockedReason: decisionBlocked,
    Dialog: RejectAction,
  },
  {
    kind: "terminal",
    capability: "withdraw_revision",
    label: "Withdraw revision request",
    icon: "fa-rotate-left",
    confirm: {
      title: "Withdraw the revision request?",
      consequence:
        "The owner is told that your request for changes is withdrawn. The record can be decided again once no other revision request is open.",
      confirmLabel: "Withdraw request",
    },
    run: withdrawRevision,
  },
];

/** *Add reviewer*, as a reviewer's footer menu and the Reviewers list name it (IR-1139). */
export const ADD_COLLEAGUE: readonly ReviewAction[] = REVIEW_ACTIONS.filter((a) => a.capability === "add_reviewer")
  .map((a) => ({ ...a, label: "Add a colleague…" }));

/**
 * What a reviewer's footer may offer. Verdicts go through *Finish review* so drafts go with them (IR-875).
 * *Request review*, *Add a colleague* and *Request documents* live in their tabs (IR-685, IR-1340, IR-1254).
 */
export const REVIEWER_FOOTER_ACTIONS: readonly ReviewAction[] =
  REVIEW_ACTIONS.filter((a) => !["route", "add_reviewer", "request_document"].includes(a.capability));
