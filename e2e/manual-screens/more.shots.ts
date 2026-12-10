// IR-1416: screenshots for STD 3.0's other manual cases, one per case. LOCAL build
// with seed_demo data: never the deployed site, never the run a log records.
import { test, expect, type Browser, type Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { as, ok, signInBrowser, type Client } from "../support/api";
import { manuscriptPdf } from "../support/pdf";
import {
  acknowledgeLikelyMatches, claimAndOpen, createDraft, newVersion, publishViaRdco, requestRevision, reviewRow, sendComments, sendToOffices, submit,
} from "../support/workflow";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, "../../docs/diagrams/std-v3/screens");
const REPO = process.env.SHOTS_COMPOSE_DIR ?? path.resolve(HERE, "../..");

let student: Client, adviser: Client, itso: Client, itsoCoord: Client, rdco: Client;
test.beforeAll(async () => {
  [student, adviser, itso, itsoCoord, rdco] = await Promise.all(
    ["student", "adviser", "itso", "itsoCoordinator", "rdco"].map((w) => as(w)),
  );
});

/** `manage.py` in the screenshot stack's backend (compose project iris-shots). */
function manage(...args: string[]): string {
  return execFileSync("docker", ["compose", "-p", "iris-shots", "exec", "-T", "backend", "python", "manage.py", ...args],
    { cwd: REPO, encoding: "utf8" });
}

async function open(page: Page, who: string, url: string) {
  await signInBrowser(page, who, url);
  await page.waitForLoadState("load");
  await page.waitForTimeout(3500);
  const skip = page.getByRole("button", { name: "Skip tour" }).filter({ visible: true });
  if (await skip.count()) { await skip.first().click(); await page.waitForTimeout(800); }
}
const shot = (page: Page, id: string) => page.screenshot({ path: path.join(OUT, `M-${id}.png`) });

/** Two screens side by side in one 1440x900 picture, each labelled. */
async function sideBySide(browser: Browser, id: string, left: { label: string; png: Buffer }, right: { label: string; png: Buffer }) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 400 }, deviceScaleFactor: 1.5 });
  const p = await ctx.newPage();
  const img = (b: Buffer) => `data:image/png;base64,${b.toString("base64")}`;
  await p.setContent(`<body style="margin:0;font:600 14px Arial;background:#e7e5e4;display:flex;gap:12px;padding:12px;box-sizing:border-box">
    ${[left, right].map((s) => `<div style="flex:1;display:flex;flex-direction:column;gap:6px"><div>${s.label}</div>
      <img src="${img(s.png)}" style="width:100%;border:1px solid #a8a29e"></div>`).join("")}</body>`);
  await p.screenshot({ path: path.join(OUT, `M-${id}.png`), fullPage: true });
  await ctx.close();
}

/** A body line naming this run, so a rerun's manuscript is never a duplicate of an earlier one. */
const RUN = `Synthetic manuscript for the STD 3.0 local-build screenshots, run ${Date.now().toString(36)}.`;
const draft = (title: string) =>
  createDraft(student, { title, type: "Thesis / Research", adviserId: adviser.userId, manuscript: manuscriptPdf(title, RUN) });

async function thesisAtAdviser(title: string): Promise<number> {
  const id = await draft(title);
  await acknowledgeLikelyMatches(student, id);
  await submit(student, id);
  await claimAndOpen(adviser, id, "adviser");
  return id;
}

test("3.5-07 the reviewer reads Supplied and New", async ({ page }) => {
  // Record 16: the seeded paper whose Adviser asked for a document; the owner uploaded and submitted it.
  await open(page, "adviser", "/records/16?section=review");
  await shot(page, "3.5-07");
});

test("3.7-06 an overdue review and its extension", async ({ page, browser }) => {
  const title = "STD-3.7-06 Flood early warning for Mandaue barangays";
  const id = await thesisAtAdviser(title);
  await sendToOffices(adviser, id, [{ party: "itso" }], "Prototype sensors: IP review.");
  manage("review_clock_for_testing", "--force", "--record", String(id), "--party", "itso", "--due-in-working-days", "-2");
  await open(page, "itso.coordinator@iris.test", "/review");
  await page.getByRole("button", { name: "Overdue only" }).click();
  await expect(page.getByRole("button", { name: "Overdue only" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText(title).first()).toBeVisible();
  await page.waitForTimeout(1000);
  const overdue = await page.screenshot();
  const assignment = (await reviewRow(itsoCoord, id, "itso")).assignment!;
  // Deadlines fall at 23:59 Asia/Manila: a week from today's Manila date.
  const manilaDay = new Date(Date.now() + 8 * 3_600_000 + 7 * 86_400_000).toISOString().slice(0, 10);
  const dueAt = new Date(`${manilaDay}T23:59:00+08:00`).toISOString();
  const refused = await itsoCoord.post(`/assignments/${assignment}/extend/`, { due_at: dueAt, reason: "" });
  expect(refused.status(), "an extension without a reason is refused").toBe(400);
  await ok(await itsoCoord.post(`/assignments/${assignment}/extend/`, {
    due_at: dueAt, reason: "Waiting on the sensor test results.",
  }), "extend with a reason");
  await claimAndOpen(itso, id, "itso");
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5, extraHTTPHeaders: { "X-Forwarded-Proto": "https" } });
  const member = await ctx.newPage();
  await open(member, "itso", `/records/${id}?section=review`);
  await member.getByRole("tab", { name: "Details" }).filter({ visible: true }).first().click();
  await expect(member.getByText(/extended from/).first()).toBeVisible({ timeout: 15000 });
  await member.waitForTimeout(800);
  const extended = await member.screenshot();
  await ctx.close();
  await sideBySide(browser, "3.7-06", { label: "ITSO coordinator: Overdue only, two working days overdue", png: overdue },
    { label: "After the extension with a reason: the review's Details, new date and original", png: extended });
});

test("3.8-03 ITSO sets an IP document's status", async ({ page }) => {
  // Attached while still a draft, so it is sent with the submission (ADR-022 Amendment 8).
  const id = await draft("STD-3.8-03 Rice husk ash water filter for upland homes");
  const slots = await student.json(`/documents/records/${id}/slots/`);
  const patent = slots.find((s: any) => s.name === "Patent Draft");
  expect(patent, "the record type has a Patent Draft slot").toBeTruthy();
  await ok(await student.multipart("post", "/documents/uploads/create/", {
    record: String(id), slot: String(patent.id),
    file: { name: "patent-draft.pdf", mimeType: "application/pdf", buffer: manuscriptPdf("Patent draft: rice husk ash filter", RUN) },
  }), "the owner attaches the Patent Draft");
  await acknowledgeLikelyMatches(student, id);
  await submit(student, id);
  await claimAndOpen(adviser, id, "adviser");
  await sendToOffices(adviser, id, [{ party: "itso" }], "A filter design: IP review.");
  await claimAndOpen(itso, id, "itso");
  await open(page, "itso", `/records/${id}`);
  await page.getByRole("combobox", { name: "Status of Patent Draft" }).selectOption({ label: "Filed" });
  await page.waitForTimeout(1500);
  await page.getByRole("heading", { name: "IP filing" }).evaluate((h) => h.scrollIntoView({ block: "start" }));
  await page.waitForTimeout(500);
  await shot(page, "3.8-03");
});

test("7.3-07 Help lists the role's tours", async ({ page }) => {
  await open(page, "itso.coordinator@iris.test", "/settings?tab=help");
  await shot(page, "7.3-07");
});

test("7.4-03 a review screen in Dark", async ({ page }) => {
  await open(page, "rdco", "/records/17?section=review");
  await page.getByRole("button", { name: /^Rita Cruz/ }).filter({ visible: true }).first().click();
  await page.waitForTimeout(800);
  await page.locator("label").filter({ hasText: /^Dark$/ }).first().click();
  await page.keyboard.press("Escape");
  await page.waitForTimeout(1500);
  await shot(page, "7.4-03");
  // Put the account back on its earlier appearance.
  await page.getByRole("button", { name: /^Rita Cruz/ }).filter({ visible: true }).first().click();
  await page.locator("label").filter({ hasText: /^System$/ }).first().click();
});

test("NFR-R2-02 AI screens say they are unavailable while Discover answers", async ({ page, browser }) => {
  // This stack runs no AI runtime (no gateway, no vendor keys): the state the case produces by stopping them.
  await open(page, "student", "/ai");
  const ai = await page.screenshot();
  await page.goto("/?q=flood");
  await page.waitForTimeout(3000);
  const discover = await page.screenshot();
  await sideBySide(browser, "NFR-R2-02", { label: "Ask IRIS with the AI runtime down", png: ai },
    { label: "Discover's keyword search at the same moment", png: discover });
});

test("6.4-04 the call's calendar file", async ({ page, browser }) => {
  await open(page, "student", "/opportunities");
  const card = page.getByRole("button", { name: /deadline to your calendar/ }).filter({ visible: true }).first();
  const [download] = await Promise.all([page.waitForEvent("download"), card.click()]);
  const ics = fs.readFileSync(await download.path(), "utf8");
  const left = await page.screenshot();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5 });
  const p = await ctx.newPage();
  await p.setContent(`<pre style="font:15px Consolas,monospace;padding:24px;white-space:pre-wrap">${ics.replace(/&/g, "&amp;").replace(/</g, "&lt;")}</pre>`);
  const right = await p.screenshot();
  await ctx.close();
  await sideBySide(browser, "6.4-04", { label: "Calls & Conferences: Add to calendar", png: left },
    { label: `${download.suggestedFilename()}, as saved`, png: right });
});

async function publishedPaper(title: string): Promise<number> {
  const id = await draft(title);
  await publishViaRdco(student, adviser, rdco, id);
  return id;
}

// Live hints need the ASGI backend (ADR-017): run this against a preview whose API is uvicorn.
test("4.2-04 RDCO's queue updates without a reload", async ({ page, browser }) => {
  const id = await publishedPaper("STD-4.2-04 Solar dryer for dried fish in Bantayan");
  await open(page, "rdco", "/rdco/download-requests");
  const before = await page.screenshot();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5 });
  const reader = await ctx.newPage();
  await open(reader, "student", `/records/${id}`);
  await ok(await student.post("/records/download-requests/", { record: id, note: "To cite in my thesis chapter 2." }), "request a download");
  await expect(page.getByText("STD-4.2-04 Solar dryer").first()).toBeVisible({ timeout: 15000 });
  await page.waitForTimeout(800);
  const after = await page.screenshot();
  await ctx.close();
  await sideBySide(browser, "4.2-04", { label: "RDCO's Download requests, before", png: before },
    { label: "The same page, after a student asked in another browser (no reload)", png: after });
});

test("2.5-04 the watermark on a downloaded copy", async ({ page }) => {
  const id = await publishedPaper("STD-2.5-04 Coral reef monitoring with low-cost cameras");
  const req = await ok(await student.post("/records/download-requests/", { record: id, note: "For my related-literature review." }), "request");
  await ok(await rdco.post(`/records/download-requests/${req.id}/approve/`), "approve");
  const res = await student.get(`/records/${id}/download/`);
  expect(res.ok(), `download: ${res.status()}`).toBeTruthy();
  const pdf = await res.body();
  // Rendered with pdf.js (the engine of Firefox's PDF reader), page 1, from the bytes the student received.
  const dist = process.env.PDFJS_DIST ?? path.resolve(HERE, "../../frontend/node_modules/pdfjs-dist/legacy/build");
  const served: Record<string, [string, Buffer]> = {
    "pdf.mjs": ["text/javascript", fs.readFileSync(path.join(dist, "pdf.mjs"))],
    "pdf.worker.mjs": ["text/javascript", fs.readFileSync(path.join(dist, "pdf.worker.mjs"))],
    "copy.pdf": ["application/pdf", pdf],
    "index.html": ["text/html", Buffer.from(`<body style="margin:0;background:#525659;display:flex;justify-content:center;padding:16px"><canvas id="c"></canvas>
      <script type="module">
        import * as pdfjs from "/pdf.mjs";
        pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.mjs";
        const doc = await pdfjs.getDocument({ url: "/copy.pdf" }).promise;
        const pg = await doc.getPage(1); const vp = pg.getViewport({ scale: 1.45 });
        const c = document.getElementById("c"); c.width = vp.width; c.height = vp.height;
        await pg.render({ canvasContext: c.getContext("2d"), viewport: vp }).promise;
        window.done = true;
      </script></body>`)],
  };
  await page.route("http://shots.local/**", (route) => {
    const [type, body] = served[new URL(route.request().url()).pathname.slice(1)] ?? ["text/plain", Buffer.from("")];
    return route.fulfill({ contentType: type, body });
  });
    page.on("pageerror", (e) => console.log("[pdf error]", e.message));
  await page.goto("http://shots.local/index.html");
  await page.waitForFunction(() => (window as any).done === true, null, { timeout: 30000 });
  await page.screenshot({ path: path.join(OUT, "M-2.5-04.png") });
});

test("2.9-03 the owner downloads the Adviser's template", async ({ page }) => {
  const id = await thesisAtAdviser("STD-2.9-03 Community pantry logistics in Lapu-Lapu");
  const tpl = await ok(await adviser.multipart("post", "/documents/my-templates/", {
    title: "Adviser endorsement letter", description: "Sign and upload with your manuscript.",
    file: { name: "endorsement-template.pdf", mimeType: "application/pdf", buffer: manuscriptPdf("Adviser endorsement letter (template)") },
  }), "upload a My Template");
  await ok(await adviser.post(`/records/${id}/document-requests/`, {
    message: "Please sign and upload the endorsement letter.", items: [{ label: "Signed endorsement letter", my_template: tpl.id }],
  }), "draft a document request");
  await sendComments(adviser, id, "Please add the signed endorsement letter.");
  await open(page, "student", `/records/${id}?section=documents`);
  await shot(page, "2.9-03");
});

test("3.6-06 a thread on a passage, after the new Version", async ({ page }) => {
  const title = "STD-3.6-06 Rainfall runoff in the Guadalupe watershed";
  const before = "Rainfall was measured with a tipping-bucket gauge at three sites.";
  const after = "Rainfall was measured with a calibrated RG3-M tipping-bucket gauge at three sites.";
  const id = await createDraft(student, { title, type: "Thesis / Research", adviserId: adviser.userId, manuscript: manuscriptPdf(title, before) });
  await acknowledgeLikelyMatches(student, id);
  await submit(student, id);
  await claimAndOpen(adviser, id, "adviser");
  const thread = await ok(await adviser.post(`/records/${id}/review-comments/`, {
    body: "Name the gauge model and say how it was calibrated.", severity: "must_fix", kind: "thread", post_now: true,
    anchor: { version: 1, page: 1, quote: before },
  }), "open a Must fix thread on the passage");
  await requestRevision(adviser, id, "Please name the rain gauge.");
  await ok(await student.multipart("patch", `/records/${id}/`, {
    abstract_file: { name: "manuscript-v2.pdf", mimeType: "application/pdf", buffer: manuscriptPdf(title, after) },
  }), "upload the edited manuscript");
  await ok(await student.post(`/records/${id}/review-comments/${thread.id}/answer/`, {
    answer: "addressed", note: "Named the RG3-M gauge and its calibration.",
  }), "answer Addressed");
  await newVersion(student, id);
  await open(page, "adviser", `/records/${id}?section=review`);
  await page.getByRole("tab", { name: /^Threads/ }).filter({ visible: true }).first().click();
  await expect(page.getByText("Name the gauge model").first()).toBeVisible({ timeout: 20000 });
  await page.waitForTimeout(4000); // the passage is followed into v2 by a worker
  await page.reload();
  await page.waitForTimeout(3500);
  await page.getByRole("tab", { name: /^Threads/ }).filter({ visible: true }).first().click();
  await page.waitForTimeout(1500);
  await shot(page, "3.6-06");
});

test("NFR-P5-02 a 51 MB PDF is refused, naming 50 MB", async ({ page }) => {
  const small = manuscriptPdf("STD-NFR-P5-02 an oversized manuscript", RUN);
  // A real PDF padded past %%EOF to 51 MB; readers ignore trailing whitespace.
  const big = Buffer.concat([small, Buffer.alloc(51 * 1024 * 1024 - small.length, 0x20)]);
  await open(page, "student", "/?publish=new");
  await page.getByRole("dialog").getByRole("radio", { name: /^Thesis \/ Research/ }).check({ force: true });
  await page.waitForTimeout(800);
  const file = path.join(fs.mkdtempSync(path.join(HERE, ".big-")), "manuscript-51MB.pdf");
  fs.writeFileSync(file, big);
  await page.locator('input[type="file"][accept=".pdf"]').first().setInputFiles(file);
  fs.rmSync(path.dirname(file), { recursive: true });
  await expect(page.getByText(/50 MB/).first()).toBeVisible();
  await page.waitForTimeout(1000);
  await shot(page, "NFR-P5-02");
});
