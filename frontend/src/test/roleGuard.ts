/**
 * What counts as deciding by role (IR-411; ui-ux/16 §1): each pattern has broken the rule before.
 * `role_name` alone does not, since `lib/access.ts` takes it to decide which screens open. Comments are
 * stripped first.
 */
const PATTERNS: ReadonlyArray<{ name: string; pattern: RegExp }> = [
  { name: "a ROLES constant", pattern: /\bROLES\.[A-Z]+\b/g },
  { name: "a role list", pattern: /\b(?:STAFF|REVIEWER|ALL|AUTHOR|REQUEST_QUEUE|AUDIT_LOG)_ROLES\b/g },
  { name: "a role hook", pattern: /\buseIs(?:Reviewer|Staff)\b/g },
  { name: "a role_name comparison", pattern: /\brole_name\s*[!=]==?|[!=]==?\s*[\w.?]*\brole_name\b/g },
  {
    name: "a role-name literal comparison",
    pattern: /[!=]==?\s*["'](?:Student|Adviser|RDCO|ITSO|IERC|KTTO)["']|["'](?:Student|Adviser|RDCO|ITSO|IERC|KTTO)["']\s*[!=]==?/g,
  },
  { name: "a role-name list", pattern: /\[\s*["'](?:Student|Adviser|RDCO|ITSO|IERC|KTTO)["']/g },
  { name: "a switch on role_name", pattern: /\bswitch\s*\(\s*[\w.?]*\brole_name\b/g },
  { name: "a Django staff flag", pattern: /\bis_(?:staff|superuser)\b/g },
  { name: "can_act", pattern: /\bcan_act\b/g },
];

function withoutComments(source: string): string {
  return source.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:"'`\\])\/\/.*$/gm, "$1");
}

export function roleDecisions(source: string): string[] {
  const code = withoutComments(source);
  const found: Array<{ at: number; text: string }> = [];
  for (const { name, pattern } of PATTERNS) {
    for (const match of code.matchAll(pattern)) {
      found.push({ at: match.index ?? 0, text: `${name}: ${match[0].trim()}` });
    }
  }
  return found.sort((a, b) => a.at - b.at).map((f) => f.text);
}
