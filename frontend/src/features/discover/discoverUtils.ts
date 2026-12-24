import { INSTITUTION } from "@/config/institution";
import React from "react";
import { parseISO, isValid, format } from "date-fns";
import type { Author, RecordListItem } from "@/types/records";
import { ipKindsLabel } from "@/types/records";
import { MATCH } from "@/components/ui/highlightRoles";

/** Records imported from Excel can arrive with authors as bare strings. */
export function formatAuthorList(
  authors: (Author | string)[] | undefined,
  max = 4,
): string {
  if (!authors || authors.length === 0) return "Authors not recorded";

  const names = authors
    .map((a) => (typeof a === "string" ? a : a?.name))
    .filter((n): n is string => Boolean(n && n.trim()));

  if (names.length === 0) return "Authors not recorded";
  if (names.length <= max) return names.join(", ");
  return `${names.slice(0, max).join(", ")} +${names.length - max} more`;
}

/* Escape a user-typed query for use in a RegExp. */

export function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/** Returns the plain string when there is nothing to highlight. */
export function highlightMatch(
  text: string | null | undefined,
  query: string,
): React.ReactNode {
  const source = text ?? "";
  const needle = query.trim();
  if (!needle) return source;

  const parts = source.split(new RegExp(`(${escapeRegExp(needle)})`, "gi"));
  return React.createElement(
    React.Fragment,
    null,
    ...parts.map((part, i) =>
      part.toLowerCase() === needle.toLowerCase()
        ? React.createElement(
            "mark",
            {
              key: i,
              className: `${MATCH} rounded-none px-px`,
            },
            part,
          )
        : part,
    ),
  );
}

/* Publication metadata only; completion and added dates are separate facts. */

export function recordYear(record: RecordListItem): number | null {
  return record.publication_year ?? null;
}

export function recordYearLabel(record: RecordListItem): string {
  return recordYear(record)?.toString() ?? "—";
}

/** Added to IRIS, distinct from publication and completion dates. */
export function indexedOnLabel(record: RecordListItem): string {
  const created = parseISO(record.created_at);
  return isValid(created) ? `Added ${format(created, "MMM d, yyyy")}` : "Added date not recorded";
}

export type BadgeTone = "topic" | "type" | "ip" | "commercial" | "extension" | "ongoing";

export type BadgeIcon = "ip" | "commercial" | "extension";

export interface MetaBadge {
  label: string;
  icon?: BadgeIcon;
  tone: BadgeTone;
}

export const BADGE_TONE_CLASS: Record<BadgeTone, string> = {
  topic:      "text-accent bg-surface text-label",
  type:       "bg-ink text-canvas",
  // Protection is the one flag in maroon (IR-357); programme flags differ by icon and word, not hue.
  ip:         "bg-surface text-accent border border-field",
  commercial: "bg-disabled-surface text-ink border border-divider/70",
  extension:  "bg-disabled-surface text-ink border border-divider/70",
  ongoing:    "bg-disabled-surface text-ink border border-divider/70",
};

/** The IP badge: the paper's filed IP kinds (IR-1356), or "IP Protected" when none is filed yet. */
export const ipTypeLabel = (kinds: RecordListItem["ip_kinds"]) => ipKindsLabel(kinds);

/**
 * Only fields the list serializer returns. `progress` adds "Accepted" for an approved Proposal, off by
 * default because catalogue views must not show it (ADR-021 §13); My Workspace opts in.
 */
export function metaBadges(
  record: RecordListItem,
  { progress = false }: { progress?: boolean } = {},
): MetaBadge[] {
  const badges: MetaBadge[] = [];

  if (record.classification_name) {
    badges.push({ label: record.classification_name, tone: "topic" });
  }

  if (record.record_type_name) {
    badges.push({ label: record.record_type_name, tone: "type" });
  }

  // *Accepted*, not "research ongoing": the *complete* act is retired (ADR-032 §2).
  if (progress && record.pipeline_status === "approved") {
    badges.push({ label: "Accepted", tone: "ongoing" });
  }

  if (record.is_ip) {
    badges.push({ label: ipTypeLabel(record.ip_kinds), icon: "ip", tone: "ip" });
  }

  if (record.for_commercialization) {
    badges.push({ label: "Commercialization", icon: "commercial", tone: "commercial" });
  }

  if (record.community_extension) {
    badges.push({ label: "Community Extension", icon: "extension", tone: "extension" });
  }

  return badges;
}


export type CitationStyle = "APA" | "MLA" | "BibTeX";

export const CITATION_STYLES: CitationStyle[] = ["APA", "MLA", "BibTeX"];


function authorNames(record: RecordListItem): string[] {
  return (record.authors ?? [])
    .map((a) => (typeof a === "string" ? a : a?.name))
    .filter((n): n is string => Boolean(n && n.trim()));
}

/** The last token is treated as the surname. */
function toApaName(fullName: string): string {
  const parts = fullName.trim().split(/\s+/);
  if (parts.length === 1) return parts[0];
  const surname = parts[parts.length - 1];
  const initials = parts
    .slice(0, -1)
    .map((p) => `${p[0].toUpperCase()}.`)
    .join(" ");
  return `${surname}, ${initials}`;
}

function bibtexKey(record: RecordListItem): string {
  const first = authorNames(record)[0] ?? `record${record.id}`;
  const surname = first.trim().split(/\s+/).pop() ?? "record";
  return `${surname.toLowerCase().replace(/[^a-z0-9]/g, "")}${recordYear(record) ?? ""}`;
}

export function buildCitation(record: RecordListItem, style: CitationStyle): string {
  const names = authorNames(record);
  const year = String(recordYear(record) ?? "n.d.");
  const title = record.title.trim();
  const institution = record.origin === "institutional" ? ` ${INSTITUTION.name}.` : "";

  if (style === "APA") {
    const authors =
      names.length === 0
        ? ""
        : names.length === 1
          ? toApaName(names[0])
          : `${names.slice(0, -1).map(toApaName).join(", ")}, & ${toApaName(names[names.length - 1])}`;
    return authors ? `${authors} (${year}). ${title}.${institution}` : `${title}. (${year}).${institution}`;
  }

  if (style === "MLA") {
    const authors =
      names.length === 0
        ? ""
        : names.length === 1
          ? names[0]
          : `${names[0]}, et al.`;
    return `${authors ? `${authors}. ` : ""}"${title}."${institution} ${year}${year.endsWith(".") ? "" : "."}`;
  }

  return [
    `@misc{${bibtexKey(record)},`,
    `  title        = {${title}},`,
    ...(names.length > 0 ? [`  author       = {${names.join(" and ")}},`] : []),
    `  year         = {${year}},`,
    ...(record.origin === "institutional" ? [`  institution  = {${INSTITUTION.name}},`] : []),
    `  note         = {IRIS record ${record.id}}`,
    `}`,
  ].join("\n");
}

export const CARD_HOOK_MAX = 145;

/** The AI Overview's hook, or the abstract's first sentence until one exists (IR-604). */
export function cardHook(record: Pick<RecordListItem, "abstract"> & { ai_hook?: string | null }): string {
  const generated = record.ai_hook?.trim();
  if (generated) return generated;

  const abstract = record.abstract?.trim() ?? "";
  const first = abstract.match(/^.*?[.!?](?=\s|$)/s)?.[0] ?? abstract;
  return first.length <= CARD_HOOK_MAX ? first : `${first.slice(0, CARD_HOOK_MAX - 1).replace(/\s+\S*$/, "")}…`;
}
