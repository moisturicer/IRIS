/**
 * The capabilities adapter, as a table (IR-411; spec §4.8, §5 Seam 1).
 *
 * Each row is a Record detail payload and a viewer, and the exact sections the
 * adapter must answer. The expected sets are written out by hand from the spec
 * and ADR-032, not recomputed the way the adapter computes them, so a wrong
 * rule shows up as a wrong row.
 *
 * **Capabilities are the server's since IR-418**, and the adapter passes them
 * through: which ones each role gets in each state is pinned at the REST seam
 * by `apps/records/test_capabilities.py`, against the endpoints themselves.
 */
import { describe, expect, it } from "vitest";

import type { DecisionFlags, RecordDetail, ReviewerSeat, SeatState } from "@/types/records";

import {
  asksForReview,
  capabilitiesFor,
  reviewHref,
  seatToOpen,
  landingSection,
  sectionsFor,
  type Capability,
  type PaperSection,
  type Viewer,
} from "./capabilities";

const OWNER = 40;
const ADVISER = 30;
const STRANGER = 99;

/** Record detail's `decision` for a viewer who may not decide (IR-270). */
const NO_DECISION: DecisionFlags = {
  party: null, outcomes: [], blocked: null, closes: null, token: null, author_hints: [],
};

/** A published Thesis no viewer below takes part in, unless a row says so. */
function record(overrides: Partial<RecordDetail> = {}): RecordDetail {
  return {
    id: 7,
    title: "Flood Prediction in the Mananga Catchment",
    abstract: "A study.",
    year_accomplished: 2026,
    year_completed: null,
    abstract_file: "https://iris.test/media/manuscripts/thesis.pdf",
    classification_name: null,
    classification: null,
    psced: null,
    record_type_name: "Thesis/Research",
    record_type: "Thesis/Research",
    pipeline_status: "published",
    is_ip: false,
    ip_kinds: [],
    for_commercialization: false,
    community_extension: false,
    access_count: 0,
    file_count: 1,
    created_at: "2026-09-01T08:00:00Z",
    authors: [],
    adviser: ADVISER,
    adviser_name: null,
    added_by: null,
    requires_ethics_review: false,
    requested_itso: false,
    requested_ierc: false,
    requested_ktto: false,
    owners: [{ id: 1, user: OWNER, email: "o@cit.edu", full_name: "O. Wner", is_primary: true }],
    is_deleted: false,
    reviews: [],
    clearances: [],
    resubmission: { count: 0, last_resubmitted_at: null, declining_office: null, offices_preserved: [] },
    stage_label: "Published",
    files: [],
    workflow_state: "published",
    workflow_state_label: "Published",
    current_holders: [],
    capabilities: ["cite"],
    can_request_document: [],
    my_seats: [],
    is_participant: false,
    routing: { send_to_rdco: false, route_as: null, targets: [] },
    office_review: { party: null, label: null, blocked: null, assignment: null },
    revision: { party: null, label: null, blocked: null, withdrawable: null, decision_blocked: null, open: [], new_version: null },
    decision: NO_DECISION,
    versions: null,
    manuscript_unsubmitted: false,
    submitter_status: null,
    ...overrides,
  };
}

/** One of the viewer's own seats, as `my_seats` carries it (IR-415). */
function seat(state: SeatState, id = 1): ReviewerSeat {
  return {
    id,
    assignment: 11,
    record: 7,
    party: "itso",
    party_label: "ITSO",
    reviewer: 51,
    reviewer_name: "ITSO Reviewer",
    state,
    state_label: state,
    source: "claimed",
    assigned_by: 51,
    assigned_at: "2026-10-01T08:00:00Z",
    opened_at: state === "assigned" ? null : "2026-10-02T08:00:00Z",
    done_at: state === "done" ? "2026-10-03T08:00:00Z" : null,
  };
}

const owner: Viewer = { id: OWNER, role_name: "Student" };
const adviser: Viewer = { id: ADVISER, role_name: "Adviser" };
const stranger: Viewer = { id: STRANGER, role_name: "Student" };
const itsoStaff: Viewer = { id: 51, role_name: "ITSO" };

interface Row {
  name: string;
  record: RecordDetail;
  viewer: Viewer | null;
  sections: PaperSection[];
}

// Changed on purpose by IR-879 (ADR-032 §10, 2026-11-04): a participant's
// sections are Overview · Review, where their reader is; Paper is a reader's only.
const ROWS: Row[] = [
  {
    name: "a reader of a published paper may cite it, and nothing else",
    record: record(),
    viewer: stranger,
    sections: ["overview", "paper"],
  },
  {
    name: "a record with no manuscript has no Paper section",
    record: record({ abstract_file: null, files: [] }),
    viewer: stranger,
    sections: ["overview"],
  },
  {
    name: "a supplementary file alone is still a paper to read",
    record: record({
      abstract_file: null,
      files: [{ id: 3, filename: "paper.pdf", url: null, size_bytes: 10, created_at: "2026-09-01T08:00:00Z", can_remove: false }],
    }),
    viewer: stranger,
    sections: ["overview", "paper"],
  },
  {
    name: "nobody signed in is nobody's participant",
    record: record({ can_request_document: ["adviser"] }),
    viewer: null,
    sections: ["overview", "paper"],
  },
  {
    name: "the owner of a draft may continue it and edit its details",
    record: record({ pipeline_status: "draft", workflow_state: "draft", workflow_state_label: "Draft" }),
    viewer: owner,
    sections: ["overview", "review"],
  },
  {
    name: "someone who can read another person's draft may not edit it",
    record: record({ pipeline_status: "draft", workflow_state: "draft", workflow_state_label: "Draft" }),
    viewer: stranger,
    sections: ["overview", "paper"],
  },
  {
    // IR-274: this asked it of a stored `declined`, the retired pipeline's
    // revision, where "Resubmit for review" needed no server offer. Every
    // revision is a new version now, offered by the server.
    name: "the owner asked for a revision is offered no new version the server did not offer",
    record: record({ pipeline_status: "in_review", workflow_state: "awaiting_resubmission" }),
    viewer: owner,
    sections: ["overview", "review"],
  },
  {
    name: "a rejected record offers its owner no author action (invariant 5)",
    record: record({ pipeline_status: "rejected", workflow_state: "rejected" }),
    viewer: owner,
    sections: ["overview", "review"],
  },
  {
    // Changed on purpose by IR-1339: a published paper reached by a plain
    // address reads as it does to anyone, its owner included.
    name: "a published record's details are not editable by its owner",
    record: record(),
    viewer: owner,
    sections: ["overview", "paper"],
  },
  {
    name: "an office that may only ask for documents is a participant, without a decision, and may attach files",
    record: record({ pipeline_status: "in_review", workflow_state: "in_review", can_request_document: ["ierc"] }),
    viewer: { id: 52, role_name: "IERC" },
    sections: ["overview", "review"],
  },
  {
    name: "an Adviser taking part may not attach files, which is an office's act",
    record: record({ pipeline_status: "in_review", workflow_state: "in_review", can_request_document: ["adviser"] }),
    viewer: adviser,
    sections: ["overview", "review"],
  },
  {
    name: "a reviewer's role alone opens nothing the server did not grant",
    record: record({ pipeline_status: "in_review", workflow_state: "in_review" }),
    viewer: adviser,
    sections: ["overview", "paper"],
  },
  {
    name: "office staff may tag the IP type of a published record (phase 1, role-derived)",
    record: record(),
    viewer: itsoStaff,
    sections: ["overview", "paper"],
  },
  {
    name: "office staff may not tag a record that is not published",
    record: record({ pipeline_status: "in_review", workflow_state: "in_review" }),
    viewer: itsoStaff,
    sections: ["overview", "paper"],
  },
  {
    name: "an Adviser is not office staff, and tags nothing",
    record: record(),
    viewer: adviser,
    sections: ["overview", "paper"],
  },
  {
    name: "a seat to work is a review to open",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "in_review",
      my_seats: [seat("assigned")],
      is_participant: true,
    }),
    viewer: itsoStaff,
    sections: ["overview", "review"],
  },
  {
    name: "a past seat holder keeps Review and Files, with nothing left to do (IR-411's gap, IR-415)",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "in_review",
      my_seats: [seat("done")],
      is_participant: true,
    }),
    viewer: itsoStaff,
    sections: ["overview", "review"],
  },
  {
    name: "an office member who never held a seat here is not a participant",
    record: record({ pipeline_status: "in_review", workflow_state: "in_review", is_participant: false }),
    viewer: itsoStaff,
    sections: ["overview", "paper"],
  },
  {
    name: "the record's Adviser, holding its review on the new model, may accept and route (IR-261)",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "submitted",
      my_seats: [{ ...seat("assigned"), party: "adviser", party_label: "Adviser", source: "entry" }],
      is_participant: true,
      routing: { send_to_rdco: true, route_as: null, targets: [] },
    }),
    viewer: adviser,
    sections: ["overview", "review"],
  },
  {
    name: "an office seat holder may route onward (IR-261)",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "in_review",
      my_seats: [seat("in_review")],
      is_participant: true,
      routing: { send_to_rdco: false, route_as: "itso", targets: [] },
    }),
    viewer: itsoStaff,
    sections: ["overview", "review"],
  },
  {
    name: "an office seat holder may clear, record a finding and add a colleague (IR-269)",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "in_review",
      my_seats: [seat("in_review")],
      is_participant: true,
      routing: { send_to_rdco: false, route_as: "itso", targets: [] },
      office_review: { party: "itso", label: "ITSO", blocked: null, assignment: 11 },
    }),
    viewer: itsoStaff,
    sections: ["overview", "review"],
  },
  {
    name: "a seat holder may ask for a revision (IR-272)",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "in_review",
      my_seats: [seat("in_review")],
      is_participant: true,
      revision: { party: "itso", label: "ITSO", blocked: null, withdrawable: null, decision_blocked: null, open: [], new_version: null },
    }),
    viewer: itsoStaff,
    sections: ["overview", "review"],
  },
  {
    name: "a party that has asked is offered the withdrawal, not a second request (IR-272)",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "awaiting_resubmission",
      my_seats: [seat("in_review")],
      is_participant: true,
      revision: {
        party: "itso", label: "ITSO", blocked: null, withdrawable: 5,
        decision_blocked: "Waiting on the author: ITSO asked for a revision.",
        open: [],
        new_version: null,
      },
    }),
    viewer: itsoStaff,
    sections: ["overview", "review"],
  },
  {
    name: "the record's Adviser may send to RDCO or reject, never publish (ADR-047)",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "in_review",
      is_participant: true,
      routing: { send_to_rdco: true, route_as: null, targets: [] },
      decision: { ...NO_DECISION, party: "adviser", outcomes: ["reject"], token: "t" },
    }),
    viewer: adviser,
    sections: ["overview", "review"],
  },
  {
    name: "a Proposal's Adviser may accept or reject it (IR-271)",
    record: record({
      record_type_name: "Proposal",
      record_type: "Proposal",
      pipeline_status: "in_review",
      workflow_state: "in_review",
      is_participant: true,
      decision: { ...NO_DECISION, party: "adviser", outcomes: ["accept", "reject"], token: "t" },
    }),
    viewer: adviser,
    sections: ["overview", "review"],
  },
  {
    name: "RDCO's reviewer may also keep the record unlisted (IR-270)",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "final_review",
      is_participant: true,
      decision: {
        ...NO_DECISION, party: "rdco", outcomes: ["publish", "keep_unlisted", "reject"], token: "t",
      },
    }),
    viewer: { id: 61, role_name: "RDCO" },
    sections: ["overview", "review"],
  },
  {
    name: "on the adviser-first model the owner is offered a new version when the server says so (IR-273)",
    record: record({
      pipeline_status: "in_review",
      workflow_state: "awaiting_resubmission",
      revision: {
        party: null, label: null, blocked: null, withdrawable: null,
        decision_blocked: "Waiting on the author: IERC asked for a revision.",
        open: [],
        new_version: { number: 2, rereview: ["IERC"], kept: ["ITSO"], blocked: null },
      },
    }),
    viewer: owner,
    sections: ["overview", "review"],
  },
  {
    name: "on the adviser-first model, without the server's offer, the owner is not offered the legacy resubmit",
    record: record({ pipeline_status: "in_review", workflow_state: "awaiting_resubmission" }),
    viewer: owner,
    sections: ["overview", "review"],
  },
  {
    name: "an accepted Proposal offers no Proposal completion and no continuation yet",
    record: record({
      record_type_name: "Proposal",
      record_type: "Proposal",
      pipeline_status: "approved",
      workflow_state: "approved",
      abstract_file: null,
    }),
    viewer: adviser,
    sections: ["overview"],
  },
];

describe("a published paper's review opens only where it is asked for (IR-1339)", () => {
  const inReview = record({ pipeline_status: "in_review", workflow_state: "in_review" });

  it.each([
    ["its owner, from Discover", record(), owner, false, ["overview", "paper"]],
    ["its owner, from My Library", record(), owner, true, ["overview", "paper", "review"]],
    ["a reviewer who took part, from Discover", record({ is_participant: true }), adviser, false, ["overview", "paper"]],
    ["a reviewer who took part, from My Reviews", record({ is_participant: true }), adviser, true, ["overview", "paper", "review"]],
    ["a reader, whatever the address asks", record(), stranger, true, ["overview", "paper"]],
    ["its owner before publication, from anywhere", inReview, owner, false, ["overview", "review"]],
    ["its owner before publication, asked for the review", inReview, owner, true, ["overview", "review"]],
  ] as const)("%s", (_name, r, viewer, asked, sections) => {
    expect(sectionsFor(r, viewer, asked)).toEqual(sections);
  });

  it.each([
    ["", false],
    ["section=overview", false],
    ["section=paper&page=3", false],
    ["review=open", true],
    ["section=overview&review=open", true],
    ["section=review", true],
    ["section=files", true],
    ["documents=open", true],
  ])("?%s asks for the review: %s", (search, asked) => {
    expect(asksForReview(new URLSearchParams(search))).toBe(asked);
  });

  it("links My Library and My Reviews to a section with the review open", () => {
    expect(reviewHref(7)).toBe("/records/7?section=review&review=open");
    expect(reviewHref(9, "overview")).toBe("/records/9?section=overview&review=open");
    expect(asksForReview(new URL(reviewHref(9, "overview"), "http://x").searchParams)).toBe(true);
  });
});

describe("where a section link lands (IR-879)", () => {
  const participant = ["overview", "review"] as const;
  const reader = ["overview", "paper"] as const;

  it.each([
    ["files", participant, { section: "review", documents: true }],
    ["paper", participant, { section: "review", documents: false }],
    ["review", participant, { section: "review", documents: false }],
    ["files", reader, { section: "overview", documents: false }],
    ["review", reader, { section: "overview", documents: false }],
    ["paper", reader, { section: "paper", documents: false }],
  ] as const)("?section=%s for %j", (value, sections, landing) => {
    expect(landingSection(value, sections)).toEqual(landing);
  });

  it("knows nothing of a value it never had", () => {
    expect(landingSection("nonsense", participant)).toBeNull();
    expect(landingSection(null, participant)).toBeNull();
  });
});

describe("the capabilities adapter", () => {
  it("returns the server's list even when client-side role and workflow fields suggest otherwise", () => {
    const payload = Object.assign(record({
      pipeline_status: "draft",
      workflow_state: "draft",
      routing: { send_to_rdco: true, route_as: "itso", targets: [] },
      my_seats: [seat("assigned")],
    }), { capabilities: ["cite", "attach_file"] as Capability[] });

    expect([...capabilitiesFor(payload)]).toEqual(["cite", "attach_file"]);
  });

  it.each(ROWS)("$name", ({ record: r, viewer, sections }) => {
    expect(sectionsFor(r, viewer)).toEqual(sections);
  });

  it("Open review records the seat not yet opened, and only that one", () => {
    expect(seatToOpen(record({ my_seats: [seat("done", 1), seat("assigned", 2)] }))?.id).toBe(2);
    expect(seatToOpen(record({ my_seats: [seat("in_review")] }))).toBeNull();
    expect(seatToOpen(record())).toBeNull();
  });

});
