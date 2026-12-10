// AC2 · Thesis/Project: the thesis contribution, end to end on one build.
//
// Adviser-first review, the Adviser's send to three parallel office pools
// (ADR-078, IR-1413), claim and coordinator assignment, a document request and
// its fulfilment, a Revision request from one office, a new Version that
// resets only that office's Clearance while the others are preserved, RDCO's
// turn opening by itself once every office has cleared, and RDCO's Decision.
//
// Workflow acts go through the API the review screens call; what a reader of
// the record is shown about them is checked in the browser.
import { expect, test } from "@playwright/test";
import { as, anonymous, ok, signInBrowser, type Client } from "../support/api";
import { newStudent } from "../support/people";
import { manuscriptPdf } from "../support/pdf";
import { ACCOUNTS, uniqueTitle } from "../support/accounts";
import { A11yLedger } from "../support/a11y";
import {
  claimAndOpen, clear, createDraft, decide, newVersion, party, releaseEmbargo,
  requestRevision, reviewRow, reviseAbstract, sendComments, sendToOffices, submit, tracker,
} from "../support/workflow";

test.describe.configure({ mode: "serial" });

const a11y = new A11yLedger();

let student: Client, adviser: Client, itso: Client, ierc: Client, ktto: Client, kttoCoordinator: Client, rdco: Client;
let recordId: number;
const title = uniqueTitle("thesis");
const OFFICES = ["itso", "ierc", "ktto"] as const;

/** How many of `client`'s notifications name this journey's record. */
async function mentions(client: Client): Promise<number> {
  const body = await client.json("/notifications/");
  const list: unknown[] = Array.isArray(body) ? body : body.results;
  return list.filter((n) => JSON.stringify(n).includes(title)).length;
}

test.beforeAll(async () => {
  [student, adviser, itso, ierc, ktto, kttoCoordinator, rdco] = await Promise.all(
    ["student", "adviser", "itso", "ierc", "ktto", "kttoCoordinator", "rdco"].map((who) => as(who)),
  );
});

test.afterAll(async () => {
  await Promise.all([student, adviser, itso, ierc, ktto, kttoCoordinator, rdco].map((c) => c?.dispose()));
});

test("draft, edit, upload and submit enter adviser-first review", async () => {
  recordId = await createDraft(student, {
    title, type: "Project", adviserId: adviser.userId, offices: { itso: true, ierc: true, ktto: true },
  });
  await reviseAbstract(student, recordId, "edited while still a draft");
  await submit(student, recordId);

  const t = await tracker(student, recordId);
  expect(party(t, "adviser").state).toBe("active");
  for (const office of OFFICES) expect(party(t, office).state).not.toBe("active");
});

test("the Adviser requests a document and the owner fulfils it", async () => {
  await claimAndOpen(adviser, recordId, "adviser");
  const created = await adviser.act(`/records/${recordId}/document-requests/`, {
    party: "adviser",
    message: "Please attach the signed adviser endorsement.",
    items: [{ label: "Signed adviser endorsement" }],
  });
  expect(created).toBeTruthy();
  // A request waits as the reviewer's draft until Finish review sends it
  // (ADR-022 Amendment 9, IR-1325); Comment only sends it and keeps the Seat.
  await sendComments(adviser, recordId, "Asking for the endorsement.");
  let t = await tracker(student, recordId);
  expect(party(t, "adviser").awaiting_document).toBe(true);

  // Fulfilment is the owner's upload against the request's item (ADR-022
  // §3.2). Once sent, the document is supplied: there is nothing for the
  // party that asked to accept (ADR-022 Amendment 10, IR-1338).
  const requests = (await student.json(`/records/${recordId}/document-requests/`)) as any[];
  const item = requests[0]?.items?.[0];
  expect(item, "the owner can read the open request and its item").toBeTruthy();
  await ok(await student.multipart("post", "/documents/submit/", {
    record: String(recordId),
    request_item: String(item.id),
    file: { name: "endorsement.pdf", mimeType: "application/pdf", buffer: manuscriptPdf("Signed adviser endorsement") },
  }), "owner fulfils the document request");
  // The owner's upload is held, theirs alone, until they send it (ADR-022
  // Amendment 8 point 4, IR-1322): Submit added documents.
  await ok(await student.post(`/records/${recordId}/documents/send/`), "owner sends the added document");

  t = await tracker(student, recordId);
  expect(party(t, "adviser").awaiting_document, "sending the document answers the request").toBe(false);
});

// Changed deliberately by IR-1413 (ADR-078 §1-2): the Adviser sends to the
// offices itself, and RDCO has no turn until every office has cleared.
test("the Adviser sends to three offices in parallel pools, and RDCO waits", async () => {
  await sendToOffices(adviser, recordId, [
    { party: "itso" },                               // pool: a member claims it
    { party: "ierc", nominees: [ierc.userId] },      // nominated reviewer
    { party: "ktto" },                               // pool: the coordinator assigns it
  ], "Prior-art, ethics and commercialisation review (IR-631 journey).");

  const t = await tracker(student, recordId);
  expect(party(t, "adviser").state, "the Adviser's turn completes on the send").toBe("completed");
  for (const office of OFFICES) expect(party(t, office).state, office).toBe("active");
  expect(party(t, "itso").in_pool).toBe(true);
  const rdcoRow = (t.parties as { party: string; state: string }[]).find((p) => p.party === "rdco");
  expect(rdcoRow?.state, "RDCO has no turn while the offices review").not.toBe("active");
});

test("a member claims from the pool and a coordinator assigns a seat", async () => {
  await claimAndOpen(itso, recordId, "itso");

  const pooled = await reviewRow(kttoCoordinator, recordId, "ktto");
  expect(pooled.assignment).toBeTruthy();
  await kttoCoordinator.act(`/assignments/${pooled.assignment}/assign/`, { reviewer: ktto.userId });
  await claimAndOpen(ktto, recordId, "ktto");
  await claimAndOpen(ierc, recordId, "ierc");
});

test("two offices clear and IERC asks for a revision", async () => {
  await clear(itso, recordId, "Prior-art search complete; no conflict.");
  await clear(ktto, recordId, "Commercialisation potential noted.");
  await requestRevision(ierc, recordId, "Consent form for human participants is missing.");

  const t = await tracker(student, recordId);
  expect(party(t, "ierc").changes_requested).toBe(true);
  expect(party(t, "itso").outcome).toBe("cleared");
  expect(party(t, "ktto").outcome).toBe("cleared");
});

test("a new Version resets only IERC; ITSO and KTTO are preserved", async ({ page }, testInfo) => {
  await reviseAbstract(student, recordId, "consent form attached");
  await newVersion(student, recordId);

  const t = await tracker(student, recordId);
  expect(party(t, "itso").preserved, "ITSO kept").toBe(true);
  expect(party(t, "ktto").preserved, "KTTO kept").toBe(true);
  expect(party(t, "ierc").preserved, "IERC reset").toBe(false);
  expect(party(t, "ierc").state).toBe("active");

  // What the owner is shown: the Review timeline on the paper's own page.
  await signInBrowser(page, ACCOUNTS.student, `/records/${recordId}`);
  const row = (label: RegExp) => page.getByRole("row").filter({ has: page.getByRole("rowheader", { name: label }) });
  await expect(row(/ITSO/)).toContainText("Preserved");
  await expect(row(/KTTO/)).toContainText("Preserved");
  await expect(row(/IERC/)).not.toContainText("Preserved");
  await a11y.scan(page, testInfo, "paper-view-after-new-version");
  await a11y.reflow360(page, "paper-view-after-new-version");
});

// Changed deliberately by IR-1413 (ADR-078 §2): RDCO's turn opens by itself,
// in its pool, once the last office clears; RDCO then claims it and decides.
test("IERC clears, RDCO's turn opens by itself, and RDCO decides", async () => {
  await claimAndOpen(ierc, recordId, "ierc");
  const toldBefore = await mentions(rdco);
  await clear(ierc, recordId, "Consent form received.");

  await expect.poll(() => mentions(rdco), { message: "the last office clearing notifies RDCO" }).toBeGreaterThan(toldBefore);
  let t = await tracker(student, recordId);
  expect(party(t, "rdco").state, "RDCO's turn opens on the last clearance").toBe("active");
  expect(party(t, "rdco").in_pool, "nobody named, so it waits in RDCO's pool").toBe(true);
  for (const office of OFFICES) expect(party(t, office).outcome, office).toBe("cleared");
  await claimAndOpen(rdco, recordId, "rdco");

  // Every paper starts embargoed and an embargoed paper is never published.
  await releaseEmbargo(rdco, recordId);
  await decide(rdco, recordId, "publish");

  t = await tracker(student, recordId);
  expect(party(t, "rdco").state).toBe("completed");

  // Published means readable by any signed-in reader with no tie to the
  // record. The catalogue is not anonymous: the API's default permission is
  // IsAuthenticated, so a signed-out request is 401 whatever it asks for.
  const reader = await newStudent("reader");
  expect((await reader.get(`/records/${recordId}/`)).status(), "an unrelated reader reads it").toBe(200);
  await reader.dispose();
  const anon = await anonymous();
  expect((await anon.get(`/api/v1/records/${recordId}/`)).status(), "signed out").toBe(401);
  await anon.dispose();
});

test("accessibility: no serious or critical findings on this journey's key screens", async ({}, testInfo) => {
  a11y.assertClean(testInfo);
});
