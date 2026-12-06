import { readFileSync } from "node:fs";

export function resolveLightColor(value: string): string {
  if (value.startsWith("#")) return value;

  const role = value.match(/var\(--iris-([\w-]+)\)/)?.[1];

  const css = readFileSync("src/index.css", "utf8");
  const root = css.match(/:root\s*\{([^}]+)\}/)?.[1];

  const channels = root?.match(
    new RegExp(`--iris-${role}:\\s*(\\d+ \\d+ \\d+);`)
  )?.[1];

  if (!channels) {
    throw new Error(`Unresolved color token: ${value}`);
  }

  return "#" + channels
    .split(" ")
    .map(n => Number(n).toString(16).padStart(2, "0"))
    .join("");
}