import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

const preservedDocumentColorFiles = new Set([
  // These files paint the manuscript or its page-bound annotations; their
  // fixed paper, image and pen colors are intentional across app themes.
  "features/records/paper-view/PaperPdfReader.tsx",
  "features/records/paper-view/ImageReader.tsx",
  "features/records/paper-view/ReaderWatermark.tsx",
  "features/records/paper-view/threads/readerAnnotations.tsx",
]);

function sourceFiles(directory: string): string[] {
  return readdirSync(directory).flatMap((name) => {
    const path = join(directory, name);
    if (statSync(path).isDirectory()) return sourceFiles(path);
    return /\.(tsx?|jsx?)$/.test(name) && !/\.test\./.test(name) ? [path] : [];
  });
}

describe("workspace dark theme adoption (IR-1377)", () => {
  it("uses semantic roles across routed workspaces while preserving document colors", () => {
    const files = [
      ...sourceFiles("src/features"),
      ...sourceFiles("src/components"),
      ...sourceFiles("src/router"),
    ];
    const offenders = files.flatMap((path) => {
      const featurePath = relative("src", path).replace(/\\/g, "/");
      if (preservedDocumentColorFiles.has(featurePath)) return [];
      // The open-thread pin deliberately stays white on the fixed rose pen hue.
      let source = readFileSync(path, "utf8").replace(/\bbg-pen text-white\b/g, "bg-pen text-pen-ink");
      if (featurePath === "components/ui/AppearanceSelector.tsx") {
        // These colors are the fixed, aria-hidden palettes shown by the Light,
        // Dark and System previews (IR-1404); the surrounding selector stays semantic.
        const previewPalettes = source.match(/^const PREVIEW_PALETTES = \{[\s\S]*?^\} as const;/m)?.[0];
        expect(previewPalettes, "the fixed preview palette map should stay explicit").toBeDefined();
        source = source.replace(previewPalettes ?? "", "");
      }
      return [...source.matchAll(/(?:^|[\s"'`])(?:[\w-]+:)*(?:bg|text|border|divide|ring|outline|accent|fill|stroke)-(?:white|stone-\d{2,3}|brand(?:-[\w-]+)?)(?:\/\d+)?(?=[\s"'`]|$)/g)]
        .map((match) => `${relative("src", path)}: ${match[0].trim()}`);
    });

    expect(offenders).toEqual([]);
  });
});
