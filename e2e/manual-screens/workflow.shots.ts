// IR-1416: screenshots for STD 3.0's manual review-workflow cases, one per case.
// Each test brings a fresh paper to the case's state through the same endpoints
// the screens call (support/workflow.ts), then opens the screen the case's
// expected output names. LOCAL build with seed_demo data: never the deployed site.
import { test, type Page } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { as, signInBrowser, type Client } from "../support/api";
import {
  acknowledgeLikelyMatches, claimAndOpen, clear, createDraft, requestRevision, reviseAbstract,
  route, sendToOffices, sendToRdco, submit, newVersion,
} from "../support/workflow";

const OUT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../docs/diagrams/std-v3/screens");

let student: Client, adviser: Client, itso: Client, ierc: Client, ktto: Client, rdco: Client;

test.beforeAll(async () => {
  [student, adviser, itso, ierc, ktto, rdco] = await Promise.all(
    ["student", "adviser", "itso", "ierc", "ktto", "rdco"].map((w) => as(w)),
  );
});

/** A Thesis / Research the demo student submitted and the Adviser has started reviewing. */
async function thesisAtAdviser(title: string): Promise<number> {
  const id = await createDraft(student, { title, type: "Thesis / Research", adviserId: adviser.userId });
  await acknowledgeLikelyMatches(student, id);
  await submit(student, id);
  await claimAndOpen(adviser, id, "adviser");
  return id;
}

/** Sent by the Adviser to the named offices, each claimed and opened. */
async function atOffices(title: string, offices: ("itso" | "ierc" | "ktto")[]): Promise<number> {
  const id = await thesisAtAdviser(title);
  await sendToOffices(adviser, id, offices.map((party) => ({ party })), "Needs IP and ethics review before RDCO.");
  const who = { itso, ierc, ktto };
  for (const o of offices) await claimAndOpen(who[o], id, o);
  return id;
}

async function open(page: Page, who: string, url: string) {
  await signInBrowser(page, who, url);
  await page.waitForLoadState("load");
  await page.waitForTimeout(3500);
  const skip = page.getByRole("button", { name: "Skip tour" }).filter({ visible: true });
  if (await skip.count()) { await skip.first().click(); await page.waitForTimeout(800); }
}
const shot = (page: Page, id: string) => page.screenshot({ path: path.join(OUT, `M-${id}.png`) });
const details = async (page: Page) => {
  await page.getByRole("tab", { name: "Details" }).filter({ visible: true }).first().click();
  await page.waitForTimeout(1200);
};
const finishReview = async (page: Page) => {
  const start = page.getByRole("button", { name: "Start review" }).filter({ visible: true });
  if (await start.count()) { await start.first().click(); await page.waitForTimeout(2000); }
  await page.getByRole("button", { name: /^Finish review/ }).filter({ visible: true }).first().click();
  await page.waitForTimeout(1200);
};

test("3.1-05 the Adviser sends to ITSO and IERC", async ({ page }) => {
  const id = await thesisAtAdviser("STD-3.1-05 Rainwater harvesting for upland schools");
  await sendToOffices(adviser, id, [{ party: "itso" }, { party: "ierc" }], "Uses survey data from minors; needs IP and ethics review.");
  await open(page, "adviser", `/records/${id}?section=review`);
  await details(page);
  await shot(page, "3.1-05");
});

test("3.2-08 RDCO routes, then cannot decide", async ({ page }) => {
  const id = await thesisAtAdviser("STD-3.2-08 Tidal energy siting in the Visayas");
  await sendToRdco(adviser, id, "Ready for RDCO.");
  await claimAndOpen(rdco, id, "rdco");
  await route(rdco, id, [{ party: "itso" }, { party: "ierc" }], "Interviews and a prototype: IP and ethics first.");
  await open(page, "rdco", `/records/${id}?section=review`);
  await finishReview(page);
  await shot(page, "3.2-08");
});

test("3.2-13 RDCO's turn opens once every office has cleared", async ({ page }) => {
  const id = await atOffices("STD-3.2-13 Mangrove carbon stock estimation", ["itso", "ierc"]);
  await clear(itso, id, "No IP concern.");
  await clear(ierc, id, "Ethics approved.");
  await claimAndOpen(rdco, id, "rdco");
  await open(page, "rdco", `/records/${id}?section=review`);
  await shot(page, "3.2-13");
});

test("3.3-07 an office finishes by clearing or requesting changes", async ({ page }) => {
  const id = await atOffices("STD-3.3-07 Barangay health records on mobile", ["ierc"]);
  await open(page, "ierc", `/records/${id}?section=review`);
  await finishReview(page);
  await shot(page, "3.3-07");
});

test("3.4-19 one office asks; only its clearance resets", async ({ page }) => {
  const id = await atOffices("STD-3.4-19 Coconut husk biochar for clay soils", ["itso", "ierc", "ktto"]);
  await clear(itso, id, "No IP concern.");
  await clear(ktto, id, "No licensing concern.");
  await requestRevision(ierc, id, "Add the consent form for the farmer interviews.");
  await reviseAbstract(student, id, "consent form added");
  await newVersion(student, id);
  await open(page, "student", `/records/${id}?section=review`);
  await details(page);
  await shot(page, "3.4-19");
});

test("3.4-20 two offices ask; one Version answers both", async ({ page }) => {
  const id = await atOffices("STD-3.4-20 Jeepney route optimisation in Cebu City", ["itso", "ierc", "ktto"]);
  await clear(itso, id, "No IP concern.");
  await requestRevision(ierc, id, "Name the data retention period.");
  await requestRevision(ktto, id, "State who owns the route data.");
  await reviseAbstract(student, id, "retention and ownership stated");
  await newVersion(student, id);
  await open(page, "student", `/records/${id}?section=review`);
  await details(page);
  await shot(page, "3.4-20");
});

test("3.4-21 RDCO asks; every office stays cleared", async ({ page }) => {
  const id = await atOffices("STD-3.4-21 Microplastics in Mactan coastal sand", ["itso", "ierc"]);
  await clear(itso, id, "No IP concern.");
  await clear(ierc, id, "Ethics approved.");
  await claimAndOpen(rdco, id, "rdco");
  await requestRevision(rdco, id, "Shorten the abstract to 250 words.");
  await reviseAbstract(student, id, "abstract shortened");
  await newVersion(student, id);
  await open(page, "rdco", `/records/${id}?section=review`);
  await details(page);
  await shot(page, "3.4-21");
});

test("3.4-22 a resubmission that changes nothing is refused", async ({ page }) => {
  const id = await atOffices("STD-3.4-22 Solar dryers for dried fish", ["ierc"]);
  await requestRevision(ierc, id, "Describe how the fish vendors consented.");
  await open(page, "student", `/records/${id}?section=documents`);
  const submitNew = page.getByRole("button", { name: /^Submit new version/ }).filter({ visible: true });
  if (await submitNew.count()) { await submitNew.first().click(); await page.waitForTimeout(1500); }
  await shot(page, "3.4-22");
});

// Run only against a backend started with RESUBMISSION_POLICY=restart_all and
// SESSION_IDLE_TIMEOUT_MINUTES=2 (STD-3.4-23 step 1, STD-NFR-S2-03 step 1).
test.describe("against the comparison-arm backend", () => {
  test.skip(process.env.SHOTS_SPECIAL_BACKEND !== "1", "needs the special backend settings");

  test("3.4-23 RESTART_ALL resets every office", async ({ page }) => {
    const id = await atOffices("STD-3.4-23 Coconut husk biochar for clay soils, restart all", ["itso", "ierc", "ktto"]);
    await clear(itso, id, "No IP concern.");
    await clear(ktto, id, "No licensing concern.");
    await requestRevision(ierc, id, "Add the consent form for the farmer interviews.");
    await reviseAbstract(student, id, "consent form added");
    await newVersion(student, id);
    await open(page, "student", `/records/${id}?section=review`);
    await details(page);
    await shot(page, "3.4-23");
  });

  test("NFR-S2-03 a page left past the idle limit signs out", async ({ page }) => {
    test.setTimeout(330_000);
    await open(page, "student", "/library");
    await page.waitForTimeout(185_000); // 3 minutes untouched, past the 2-minute limit
    await page.reload();
    await page.waitForTimeout(4000);
    await shot(page, "NFR-S2-03");
  });
});
