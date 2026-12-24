/**
 * The server's types are system names, so the tag names only the kind of thing (audit US-10). An unmapped
 * type falls back to its own name, cut and sentence-cased, never a raw code.
 */
const PLAIN: Record<string, string> = {
  "New Record (Proposal / Thesis)": "New submission",
  "New Record (Project)": "New submission",
  "Record Routed": "Sent for review",
  "New Version Submitted": "New version",
  "Office Review Complete": "Office review finished",
  "Record Advanced": "Moved on",
};

export function notificationTypeLabel(name: string): string {
  const known = PLAIN[name];
  if (known) return known;
  const base = name.split(/\s+[(-]/)[0].trim();
  if (!base) return "";
  // Acronyms keep their capitals.
  const words = base.split(/\s+/).map((word, i) =>
    word.length > 1 && word === word.toUpperCase() ? word : i === 0 ? word : word.toLowerCase(),
  );
  const first = words[0];
  words[0] = first.length > 1 && first === first.toUpperCase()
    ? first
    : first.charAt(0).toUpperCase() + first.slice(1).toLowerCase();
  return words.join(" ");
}
