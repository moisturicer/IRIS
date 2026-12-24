/**
 * axe-core against a rendered screen (IR-210), failing on serious and critical only
 * (`docs/ui-ux/12-accessibility.md` §6), which `jest-axe` can't do. jsdom has no layout, so colour contrast
 * is disabled here and stays a manual check.
 */
import axe, { type AxeResults, type Result } from "axe-core";

/** The impacts that fail a build. `moderate` and `minor` are reported, not fatal. */
const BLOCKING_IMPACTS = new Set(["serious", "critical"]);

function format(violations: Result[]): string {
  return violations
    .map((violation) => {
      const targets = violation.nodes
        .map((node) => `      at ${node.target.join(" ")}`)
        .join("\n");
      return (
        `  [${violation.impact}] ${violation.id}: ${violation.help}\n` +
        `    ${violation.helpUrl}\n${targets}`
      );
    })
    .join("\n\n");
}

/** Takes the render's container, not `document.body`, so two screens in a file can't be confused. */
export async function expectNoBlockingA11yViolations(container: HTMLElement): Promise<void> {
  const results: AxeResults = await axe.run(container, {
    rules: {
      // See the module docstring: jsdom has no layout engine.
      "color-contrast": { enabled: false },
      // A fragment is not a document, so page-level landmark rules don't apply (they belong in e2e, IR-219).
      region: { enabled: false },
    },
  });

  const blocking = results.violations.filter((v) => BLOCKING_IMPACTS.has(v.impact ?? ""));

  if (blocking.length > 0) {
    throw new Error(
      `axe-core found ${blocking.length} serious/critical accessibility ` +
        `violation(s):\n\n${format(blocking)}`,
    );
  }
}
