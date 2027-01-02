/**
 * Surface roles and the quiet tone (IR-558; 01-design-system.md section 0).
 *
 * Theme-aware canvas, content surfaces, overlays and scrims, defined once in
 * Tailwind, so a chip on a card inherits the card's white rather than adding
 * a grey of its own.
 */
import { describe, expect, it } from "vitest";
import resolveConfig from "tailwindcss/resolveConfig";

// @ts-expect-error -- the config is plain JS and ships no declaration file
import tailwindConfig from "../../../tailwind.config.js";

import { PILL_SECONDARY } from "./pillStyles";
import { TONES } from "./statusTones";
import { readFileSync } from "node:fs";

const themeCss = readFileSync("src/index.css", "utf8");
const colors = resolveConfig(tailwindConfig).theme.colors as Record<string, unknown>;

// Pin the original values at their new source, not merely the variable names.
const tokens = (selector: string): Record<string, string> => {
  const block = themeCss.split(selector + " {")[1]?.split("}")[0];
  if (!block) throw new Error("Missing theme: " + selector);
  return Object.fromEntries(Array.from(block.matchAll(/--iris-([\w-]+): (\d+ \d+ \d+);/g), ([, role, rgb]) => [
    role, "#" + rgb.split(" ").map((n) => Number(n).toString(16).padStart(2, "0")).join("").toUpperCase(),
  ]));
};
const light = tokens(":root");
const dark = { ...light, ...tokens(':root[data-theme="dark"]') };
const binding = (role: string) => `rgb(var(--iris-${role}) / <alpha-value>)`;

describe("surface roles", () => {
  // IR-1132: every page sits on white, as Discover does. The ground is still
  // its own role, so a screen asks for `canvas` and the ground can change
  // again in one place, but it is no longer a grey of its own.
  it("defines canvas, surface and overlay as opaque white, once", () => {
    for (const role of ["canvas", "surface", "overlay"]) {
      expect(colors[role]).toBe(binding(role));
      expect(light[role]).toBe("#FFFFFF");
    }
  });
});

describe("the quiet tone and the secondary pill", () => {
  it("have no fill of their own, so they inherit the surface they sit on", () => {
    expect(TONES.quiet).toMatch(/\bbg-transparent\b/);
    expect(PILL_SECONDARY).toMatch(/\bbg-transparent\b/);
    expect(TONES.quiet).not.toMatch(/\bbg-(?!transparent)/);
    expect(PILL_SECONDARY).not.toMatch(/(?<!hover:)\bbg-(?!transparent)/);
  });

  it("use the semantic divider outline", () => {
    expect(TONES.quiet).toContain("ring-divider");
    expect(PILL_SECONDARY).toContain("ring-divider");
  });

  // IR-1290: five tones, each told apart by its text and outline colour.
  it("stay told apart from the other tones by text and outline once quiet loses its fill", () => {
    expect(new Set(Object.values(TONES)).size).toBe(5);
    expect(TONES.quiet).toContain("text-ink");
    expect(TONES.active).toContain("text-review");
    expect(TONES.active).toContain("ring-review-line");
    expect(TONES.cleared).toContain("text-cleared");
    expect(TONES.cleared).toContain("ring-cleared-line");
    expect(TONES.attention).toContain("text-attention");
    expect(TONES.attention).toMatch(/\bring-focus\b/);
    expect(TONES.settled).toContain("ring-ink");
  });

  // IR-1290 replaces IR-1097's "only Attention is filled": a status is always
  // a white chip with its tone in the text and the outline. A solid maroon fill
  // is the one action to take next, so no status may wear it, Attention
  // included, and a status never reads as a button, a selection or a here by
  // its fill alone.
  it("fill no tone", () => {
    for (const [tone, classes] of Object.entries(TONES)) {
      expect(classes, tone).not.toMatch(/(?<![:\w-])bg-(?!transparent|surface\b|white\b)/);
    }
  });
});

describe("the highlight tokens (IR-1097, D6)", () => {
  it("define the match yellow and the current match, with the prototype's values", () => {
    expect(colors.hl).toEqual({ DEFAULT: binding("hl"), now: binding("hl-now"), ink: binding("hl-ink") });
    expect([light.hl, light["hl-now"]]).toEqual(["#F7E08F", "#F2C94C"]);
  });

  it("define the reviewer's pen: underline, fill and the open thread's passage", () => {
    expect(colors.pen).toEqual({ DEFAULT: binding("pen"), wash: binding("pen-wash"), now: binding("pen-now"), ink: binding("pen-ink") });
    expect([light.pen, light["pen-wash"], light["pen-now"]]).toEqual(["#B4474B", "#FBEAEA", "#F5D5D6"]);
  });

  // IR-1290: the two status hues, with the values the contrast figures in
  // DESIGN.md were computed from.
  it("define the cleared green and the review amber: text, outline and wash", () => {
    for (const role of ["cleared", "review"]) {
      expect(colors[role]).toEqual({ DEFAULT: binding(role), line: binding(role + "-line"), wash: binding(role + "-wash") });
    }
    expect([light.cleared, light["cleared-line"], light["cleared-wash"]]).toEqual(["#1E6B3F", "#3F8A5A", "#EAF3EC"]);
    expect([light.review, light["review-line"], light["review-wash"]]).toEqual(["#8A5300", "#B07A1E", "#FBF0DA"]);
  });

  it("define the pressed filled button as brand-press, and drop gold and cream", () => {
    expect((colors.brand as Record<string, string>).press).toBe("#5A0C0F");
    expect(colors.gold).toBeUndefined();
    expect(colors.cream).toBeUndefined();
  });
});


describe("semantic themes (IR-1371)", () => {
  it("pins light values and maps every role to a shared CSS variable", () => {
    expect(light).toEqual({
      "canvas": "#FFFFFF",
      "surface": "#FFFFFF",
      "overlay": "#FFFFFF",
      "scrim": "#1C1917",
      "selected": "#E7E5E4",
      "divider": "#D6D3D1",
      "ink": "#1C1917",
      "ink-quiet": "#57534E",
      "action": "#6B0F12",
      "action-hover": "#8B1316",
      "action-press": "#5A0C0F",
      "action-ink": "#FFFFFF",
      "action-line": "#6B0F12",
      "accent": "#6B0F12",
      "field": "#8F8884",
      "focus": "#6B0F12",
      "disabled-ink": "#A8A29E",
      "disabled-surface": "#F5F5F4",
      "cleared": "#1E6B3F",
      "cleared-line": "#3F8A5A",
      "cleared-wash": "#EAF3EC",
      "review": "#8A5300",
      "review-line": "#B07A1E",
      "review-wash": "#FBF0DA",
      "attention": "#6B0F12",
      "hl": "#F7E08F",
      "hl-now": "#F2C94C",
      "hl-ink": "#1C1917",
      "pen": "#B4474B",
      "pen-wash": "#FBEAEA",
      "pen-now": "#F5D5D6",
      "pen-ink": "#1C1917",
      "binding": "#6B0F12",
      "paper": "#FFFFFF",
      "paper-ink": "#1C1917"
    });
    expect(Object.keys(dark).sort()).toEqual(Object.keys(light).sort());
    for (const role of Object.keys(light)) {
      const [first, ...rest] = role.split("-");
      const token = colors[first];
      const value = typeof token === "string" ? token : (token as Record<string, unknown> | undefined)?.[rest.join("-") || "DEFAULT"];
      expect(value, role).toBe(binding(role));
    }
    expect(dark.canvas).toBe("#181716");
    expect(dark.surface).toBe("#201E1D");
    expect(dark.overlay).toBe("#292624");
    expect(dark.scrim).toBe("#000000");
    expect(dark.selected).toBe("#34302E");
    for (const palette of [light, dark]) expect(palette.divider).not.toBe(palette.field);
    for (const role of ["binding", "paper", "paper-ink", "hl", "hl-now", "hl-ink", "pen", "pen-wash", "pen-now", "pen-ink"]) {
      expect(dark[role], role).toBe(light[role]);
    }
  });

  const luminance = (hex: string) => {
    const channels = hex.slice(1).match(/../g)!.map((x) => parseInt(x, 16) / 255)
      .map((c) => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
    return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
  };
  const contrast = (a: string, b: string) => {
    const x = luminance(a), y = luminance(b);
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
  };
  const pairs: Array<[string, string, number]> = [
    [
      "ink-quiet",
      "selected",
      3
    ],
    [
      "ink",
      "canvas",
      4.5
    ],
    [
      "ink-quiet",
      "canvas",
      4.5
    ],
    [
      "accent",
      "canvas",
      4.5
    ],
    [
      "cleared",
      "canvas",
      4.5
    ],
    [
      "review",
      "canvas",
      4.5
    ],
    [
      "attention",
      "canvas",
      4.5
    ],
    [
      "field",
      "canvas",
      3
    ],
    [
      "focus",
      "canvas",
      3
    ],
    [
      "action-line",
      "canvas",
      3
    ],
    [
      "cleared-line",
      "canvas",
      3
    ],
    [
      "review-line",
      "canvas",
      3
    ],
    [
      "attention",
      "canvas",
      3
    ],
    [
      "ink",
      "surface",
      4.5
    ],
    [
      "ink-quiet",
      "surface",
      4.5
    ],
    [
      "accent",
      "surface",
      4.5
    ],
    [
      "cleared",
      "surface",
      4.5
    ],
    [
      "review",
      "surface",
      4.5
    ],
    [
      "attention",
      "surface",
      4.5
    ],
    [
      "field",
      "surface",
      3
    ],
    [
      "focus",
      "surface",
      3
    ],
    [
      "action-line",
      "surface",
      3
    ],
    [
      "cleared-line",
      "surface",
      3
    ],
    [
      "review-line",
      "surface",
      3
    ],
    [
      "attention",
      "surface",
      3
    ],
    [
      "ink",
      "overlay",
      4.5
    ],
    [
      "ink-quiet",
      "overlay",
      4.5
    ],
    [
      "accent",
      "overlay",
      4.5
    ],
    [
      "cleared",
      "overlay",
      4.5
    ],
    [
      "review",
      "overlay",
      4.5
    ],
    [
      "attention",
      "overlay",
      4.5
    ],
    [
      "field",
      "overlay",
      3
    ],
    [
      "focus",
      "overlay",
      3
    ],
    [
      "action-line",
      "overlay",
      3
    ],
    [
      "cleared-line",
      "overlay",
      3
    ],
    [
      "review-line",
      "overlay",
      3
    ],
    [
      "attention",
      "overlay",
      3
    ],
    [
      "ink",
      "selected",
      4.5
    ],
    [
      "ink-quiet",
      "selected",
      4.5
    ],
    [
      "accent",
      "selected",
      4.5
    ],
    [
      "focus",
      "selected",
      3
    ],
    [
      "action-ink",
      "action",
      4.5
    ],
    [
      "action-ink",
      "action-hover",
      4.5
    ],
    [
      "action-ink",
      "action-press",
      4.5
    ],
    [
      "cleared",
      "cleared-wash",
      4.5
    ],
    [
      "review",
      "review-wash",
      4.5
    ],
    [
      "hl-ink",
      "hl",
      4.5
    ],
    [
      "hl-ink",
      "hl-now",
      4.5
    ],
    [
      "pen-ink",
      "pen-wash",
      4.5
    ],
    [
      "pen-ink",
      "pen-now",
      4.5
    ],
    [
      "pen",
      "paper",
      3
    ],
    [
      "pen",
      "pen-wash",
      3
    ],
    [
      "pen",
      "pen-now",
      3
    ],
    [
      "action-ink",
      "binding",
      4.5
    ],
    [
      "paper-ink",
      "paper",
      4.5
    ]
  ];
  it.each([ ["light", light], ["dark", dark] ] as const)("%s palette meets applicable contrast targets", (_theme, palette) => {
    for (const [fg, bg, min] of pairs) {
      expect(contrast(palette[fg], palette[bg]), fg + " on " + bg).toBeGreaterThanOrEqual(min);
    }
  });
});
