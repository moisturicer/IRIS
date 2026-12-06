import { readFileSync } from "node:fs";
import { afterEach, expect, it, vi } from "vitest";

const bootstrap = readFileSync("public/theme-v1.js", "utf8");
const key = "iris_theme_preference";

function boot() {
  // jsdom's test document does not load index.html's classic head script.
  window.eval(bootstrap);
}

function expectTheme(value: string) {
  expect(document.documentElement.dataset.theme).toBe(value);
  expect(document.documentElement.style.colorScheme).toBe(value);
}

afterEach(() => {
  window.irisTheme.setPreference("light");
  localStorage.removeItem(key);
  vi.unstubAllGlobals();
  vi.resetModules();
});

it.each([null, "invalid", "light", "dark"])("restores %s on a dark OS", (saved) => {
  const matchMedia = vi.fn(() => ({ matches: true }));
  vi.stubGlobal("matchMedia", matchMedia);
  if (saved !== null) localStorage.setItem(key, saved);
  boot();
  expectTheme(saved === "dark" ? "dark" : "light");
  expect(matchMedia).not.toHaveBeenCalled();
});

it("restores System, follows OS changes and stops listening after an explicit choice", async () => {
  const media = Object.assign(new EventTarget(), { matches: true });
  const remove = vi.spyOn(media, "removeEventListener");
  vi.stubGlobal("matchMedia", () => media);
  localStorage.setItem(key, "system");
  boot();
  expectTheme("dark");
  const { useUIStore } = await import("./ui.store");
  expect(useUIStore.getState().themePreference).toBe("system");
  media.matches = false;
  media.dispatchEvent(new Event("change"));
  expectTheme("light");
  useUIStore.getState().setThemePreference("dark");
  expect(remove).toHaveBeenCalledOnce();
  expect(useUIStore.getState().themePreference).toBe("dark");
  expect(localStorage.getItem(key)).toBe("dark");
  media.dispatchEvent(new Event("change"));
  expectTheme("dark");
  boot();
  expectTheme("dark");
  useUIStore.getState().setThemePreference("system");
  expectTheme("light");
  expect(localStorage.getItem(key)).toBe("system");
});

it("defaults to Light and still applies choices when storage is unavailable", async () => {
  vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("denied"); });
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("denied"); });
  boot();
  expectTheme("light");
  const { useUIStore } = await import("./ui.store");
  useUIStore.getState().setThemePreference("dark");
  expectTheme("dark");
  expect(useUIStore.getState().themePreference).toBe("dark");
});
