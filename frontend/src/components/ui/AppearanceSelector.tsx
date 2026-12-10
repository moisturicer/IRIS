import { COLOUR_TRANSITION } from "@/components/ui/interaction";
import type { ThemePreference } from "@/store/ui.store";

const APPEARANCES: ReadonlyArray<{ value: ThemePreference; label: string }> = [
  { value: "light", label: "Light" },
  { value: "dark", label: "Dark" },
  { value: "system", label: "System" },
];

const PREVIEW_PALETTES = {
  light: {
    canvas: "bg-white",
    sidebar: "bg-stone-100",
    sidebarMark: "bg-stone-400",
    heading: "bg-stone-700",
    card: "bg-white border border-stone-200",
    cardMark: "bg-stone-300",
  },
  dark: {
    canvas: "bg-stone-950",
    sidebar: "bg-stone-900",
    sidebarMark: "bg-stone-600",
    heading: "bg-stone-200",
    card: "bg-stone-900 border border-stone-700",
    cardMark: "bg-stone-500",
  },
} as const;

interface AppearanceSelectorProps {
  name: string;
  preference: ThemePreference;
  onPreferenceChange: (preference: ThemePreference) => void;
}

function MiniatureLayout({ palette }: { palette: keyof typeof PREVIEW_PALETTES }) {
  const colors = PREVIEW_PALETTES[palette];

  return (
    <span data-preview-palette={palette} className={`flex min-w-0 flex-1 ${colors.canvas}`}>
      <span className={`flex w-1/4 shrink-0 flex-col items-center gap-1 px-1 pt-1 ${colors.sidebar}`}>
        <span className={`h-1 w-full rounded-full ${colors.sidebarMark}`} />
        <span className={`h-1 w-2/3 rounded-full ${colors.sidebarMark}`} />
      </span>
      <span className="flex min-w-0 flex-1 flex-col gap-1 p-1">
        <span className={`h-1 w-2/3 rounded-full ${colors.heading}`} />
        <span className={`flex min-h-0 flex-1 flex-col justify-center gap-1 rounded-spotlight p-1 ${colors.card}`}>
          <span className={`h-1 w-full rounded-full ${colors.cardMark}`} />
          <span className={`h-1 w-2/3 rounded-full ${colors.cardMark}`} />
        </span>
        <span className={`h-1 w-full rounded-full ${colors.card}`} />
      </span>
    </span>
  );
}

function AppearancePreview({ preference }: { preference: ThemePreference }) {
  const palettes: ReadonlyArray<keyof typeof PREVIEW_PALETTES> = preference === "system"
    ? ["light", "dark"]
    : [preference];

  return (
    <span
      aria-hidden="true"
      data-appearance-preview
      className="flex h-12 w-full min-w-0 overflow-hidden rounded-spotlight border border-divider"
    >
      {palettes.map((palette) => <MiniatureLayout key={palette} palette={palette} />)}
    </span>
  );
}

/** A reusable, native-radio appearance choice with a fixed palette preview. */
export function AppearanceSelector({ name, preference, onPreferenceChange }: AppearanceSelectorProps) {
  return (
    <fieldset className="mx-2 mt-2 min-w-0 border-b border-divider pb-2">
      <legend className="text-xs font-semibold text-ink">Appearance</legend>
      <div className="grid min-w-0 grid-cols-3 gap-1">
        {APPEARANCES.map(({ value, label }) => (
          <label key={value} className="min-w-0 cursor-pointer">
            <input
              className="peer sr-only"
              type="radio"
              name={name}
              value={value}
              checked={preference === value}
              onChange={() => onPreferenceChange(value)}
            />
            <span
              data-appearance-tile
              className={`flex min-h-11 min-w-0 flex-col items-center gap-1 rounded-control px-1.5 py-1 text-xs font-medium text-ink hover:bg-selected/40 peer-checked:bg-selected/60 peer-checked:text-accent peer-focus-visible:ring-2 peer-focus-visible:ring-focus peer-focus-visible:ring-offset-2 ${COLOUR_TRANSITION}`}
            >
              <AppearancePreview preference={value} />
              <span>{label}</span>
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
