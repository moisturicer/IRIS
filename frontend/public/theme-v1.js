// Loaded synchronously in the head, before stylesheets or the React bundle.
// nginx caches JS immutably: version this URL whenever its contents change.
(() => {
  const key = "iris_theme_preference";
  const root = document.documentElement;
  let media;
  let preference = "light";

  function apply() {
    const dark = preference === "dark" || (preference === "system" && media?.matches);
    const theme = dark ? "dark" : "light";
    root.dataset.theme = theme;
    root.style.colorScheme = theme;
  }

  function select(value) {
    media?.removeEventListener("change", apply);
    preference = value === "system" || value === "dark" ? value : "light";
    media = preference === "system" ? window.matchMedia?.("(prefers-color-scheme: dark)") : undefined;
    media?.addEventListener("change", apply);
    apply();
  }

  let saved;
  try {
    saved = localStorage.getItem(key);
  } catch {
    // The browser can refuse access to storage entirely.
  }
  select(saved);

  window.irisTheme = {
    get preference() { return preference; },
    setPreference(value) {
      select(value);
      try {
        localStorage.setItem(key, preference);
      } catch {
        // The chosen appearance still applies for this page.
      }
    },
  };
})();
