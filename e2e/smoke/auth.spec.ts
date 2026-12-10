// IR-904 smoke: sign-in and the session gate, with the network mocked.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "./support/mock-api";
import { mockShell, signedIn, student, token } from "./support/fixtures";

test("a signed-out visitor to a protected page is sent to the sign-in screen", async ({ page }) => {
  await page.goto("/records/mine");
  await expect(page).toHaveURL(/\/login/);
  await expect(page.getByLabel("Email Address")).toBeVisible();
});

test("the sign-in screen has no serious or critical accessibility findings", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByLabel("Email Address")).toBeVisible();
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);
});

test("the privacy notice scrolls by keyboard and restores its trigger focus (IR-1406)", async ({ page, api }) => {
  const text = Array.from({ length: 45 }, (_, index) =>
    `Section ${index + 1}: this paragraph adds enough notice text to require scrolling in the dialog.`,
  ).join("\n\n");
  api.on("GET", "/auth/notice/", {
    version: 1,
    text,
    published_at: "2026-11-02T08:00:00Z",
  });

  await page.goto("/login");
  const trigger = page.getByRole("link", { name: "Data privacy" });
  await trigger.focus();
  await page.keyboard.press("Enter");

  const dialog = page.getByRole("dialog", { name: "Data privacy" });
  const close = dialog.getByRole("button", { name: "Close" });
  const content = page.getByRole("region", { name: "Data privacy content" });
  await expect(dialog).toBeVisible();
  await expect(close).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(content).toBeFocused();

  const viewport = await content.evaluate((element) => ({
    clientHeight: element.clientHeight,
    scrollHeight: element.scrollHeight,
  }));
  expect(viewport.scrollHeight).toBeGreaterThan(viewport.clientHeight);

  await page.keyboard.press("PageDown");
  await expect.poll(() => content.evaluate((element) => element.scrollTop)).toBeGreaterThan(0);
  await page.keyboard.press("End");
  await expect.poll(async () => content.evaluate((element) =>
    element.scrollTop + element.clientHeight >= element.scrollHeight,
  )).toBe(true);

  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(trigger).toBeFocused();
});

test("rejected credentials keep the visitor on sign-in with an explanation", async ({ page, api }) => {
  api.on("POST", "/auth/login/", { detail: "Invalid credentials." }, 401);
  await page.goto("/login");
  await page.getByLabel("Email Address").fill("student@cit.edu");
  await page.getByLabel("Password", { exact: true }).fill("wrong-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  // Said in a dialog in front of the form, so the form does not move (IR-1303).
  await expect(page.getByRole("alertdialog", { name: "Invalid email or password" })).toBeVisible();
  await expect(page).toHaveURL(/\/login/);
});

// IR-1364. Submitted from a field, so the browser is in its keyboard-focus mode
// and would outline whatever control the dialog focused. jsdom draws no outline.
test("the error dialog opens with no outline on its X, and Tab still shows one", async ({ page, api }) => {
  api.on("POST", "/auth/login/", { detail: "Invalid credentials." }, 401);
  await page.goto("/login");
  await page.getByLabel("Email Address").fill("student@cit.edu");
  await page.getByLabel("Password", { exact: true }).fill("wrong-password");
  await page.keyboard.press("Enter");
  const dialog = page.getByRole("alertdialog", { name: "Invalid email or password" });
  const close = dialog.getByRole("button", { name: "Close" });
  await expect(dialog).toBeFocused();
  await expect(dialog).toHaveCSS("outline-color", "rgba(0, 0, 0, 0)");
  await expect(close).toHaveCSS("outline-style", "none");
  await page.keyboard.press("Tab");
  await expect(close).toBeFocused();
  await expect(close).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
});

test("Account locked opens with no outline on its X, and Tab still shows one", async ({ page, api }) => {
  api.on("POST", "/auth/login/", { detail: "Account is locked.", code: "locked_by_admin" }, 403);
  await page.goto("/login");
  await page.getByLabel("Email Address").fill("student@cit.edu");
  await page.getByLabel("Password", { exact: true }).fill("any-password");
  await page.keyboard.press("Enter");
  const dialog = page.getByRole("dialog", { name: "Account Locked" });
  const close = dialog.getByRole("button", { name: "Close" });
  await expect(dialog).toBeFocused();
  await expect(close).toHaveCSS("outline-style", "none");
  await page.keyboard.press("Tab");
  await expect(close).toHaveCSS("outline-style", "solid");
});

// IR-1365. With the icon font blocked, an icon drawn by that font has no size.
test("a pop-up's X is drawn when the icon font does not load", async ({ page }) => {
  await page.route("**/cdnjs.cloudflare.com/**", (route) => route.abort());
  await page.goto("/login");
  await page.getByRole("link", { name: "Terms" }).click();
  const close = page.getByRole("dialog").getByRole("button", { name: "Close" });
  await expect(close.locator(":scope > *")).toBeVisible();
  await close.click();
  await expect(page.getByRole("dialog")).toBeHidden();
});

test("valid credentials land on Discover", async ({ page, api }) => {
  mockShell(api);
  api.on("POST", "/auth/login/", { user: student(), access: token(), remembered: false });
  await page.goto("/login");
  await page.getByLabel("Email Address").fill("student@cit.edu");
  await page.getByLabel("Password", { exact: true }).fill("any-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { name: "Discover", level: 1 })).toBeVisible();
});

test("a load restores the session from the server's cookie (ADR-072)", async ({ page, api }) => {
  await signedIn(page, api);
  mockShell(api);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Discover", level: 1 })).toBeVisible();
  expect(api.seen).toContain("POST /auth/token/refresh/");
});
