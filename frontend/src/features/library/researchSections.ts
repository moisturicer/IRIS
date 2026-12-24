/**
 * My research, grouped by who has each record now (IR-410; spec §4.9). Every rule reads a server field;
 * nothing here works out a stage. A record lands in the first section whose rule it meets, and the rules
 * cover every `PipelineStatus`.
 */
import type { MyResearchItem, Party } from "@/types/records";

export type ResearchSectionId =
  | "waiting" | "adviser" | "offices" | "rdco" | "review"
  | "drafts" | "finished" | "deleting" | "archived";

export interface ResearchSection {
  id:     ResearchSectionId;
  title:  string;
  note?:  string;
  items:  MyResearchItem[];
}

const OFFICES: ReadonlySet<Party> = new Set<Party>(["itso", "ierc", "ktto"]);

const holds = (item: MyResearchItem, test: (party: Party) => boolean) =>
  item.holders.some((holder) => test(holder.party));

/** In display order; the first match wins. */
const RULES: ReadonlyArray<Omit<ResearchSection, "items"> & { match: (item: MyResearchItem) => boolean }> = [
  {
    id: "waiting",
    title: "Waiting on you",
    note: "A reviewer needs something from you before review can go on.",
    match: (item) => item.workflow_state === "awaiting_resubmission" || item.workflow_state === "awaiting_document",
  },
  { id: "drafts", title: "Drafts", note: "Not yet submitted.", match: (item) => item.pipeline_status === "draft" },
  {
    id: "rdco",
    title: "With RDCO for a decision",
    match: (item) => item.pipeline_status === "in_review" && holds(item, (party) => party === "rdco"),
  },
  {
    id: "offices",
    title: "With the offices",
    note: "Reviewed in parallel. An office that has cleared stays cleared if another asks for revisions.",
    match: (item) => item.pipeline_status === "in_review" && holds(item, (party) => OFFICES.has(party)),
  },
  {
    id: "adviser",
    title: "With your Adviser",
    match: (item) => item.pipeline_status === "in_review" && holds(item, (party) => party === "adviser"),
  },
  { id: "review", title: "In review", match: (item) => item.pipeline_status === "in_review" },
  {
    id: "finished",
    title: "Finished",
    note: "Accepted, published or kept unlisted.",
    match: (item) => ["published", "approved", "completed"].includes(item.pipeline_status),
  },
  {
    id: "deleting",
    title: "Deletion requested",
    match: (item) => item.pipeline_status === "pending_delete",
  },
  {
    id: "archived",
    title: "Archived",
    note: "Rejected records, kept for your reference.",
    match: (item) => item.pipeline_status === "rejected",
  },
];

const DISPLAY_ORDER: readonly ResearchSectionId[] = [
  "waiting", "adviser", "offices", "rdco", "review", "drafts", "finished", "deleting", "archived",
];

export function groupResearch(items: readonly MyResearchItem[]): ResearchSection[] {
  const filed = new Map<ResearchSectionId, MyResearchItem[]>();
  for (const item of items) {
    const rule = RULES.find((r) => r.match(item));
    if (!rule) continue;
    filed.set(rule.id, [...(filed.get(rule.id) ?? []), item]);
  }
  return DISPLAY_ORDER.flatMap((id) => {
    const found = filed.get(id);
    if (!found?.length) return [];
    const rule = RULES.find((r) => r.id === id)!;
    return [{ id: rule.id, title: rule.title, note: rule.note, items: found }];
  });
}

/** Each filter is a set of sections. */
export type ResearchFilter = "all" | "waiting" | "review" | "drafts" | "finished";

export const RESEARCH_FILTERS: { value: ResearchFilter; label: string }[] = [
  { value: "all",      label: "All" },
  { value: "waiting",  label: "Needs your action" },
  { value: "review",   label: "In review" },
  { value: "drafts",   label: "Drafts" },
  { value: "finished", label: "Finished" },
];

const FILTER_SECTIONS: Record<Exclude<ResearchFilter, "all">, readonly ResearchSectionId[]> = {
  waiting:  ["waiting"],
  review:   ["adviser", "offices", "rdco", "review"],
  drafts:   ["drafts"],
  finished: ["finished", "deleting", "archived"],
};

export function inFilter(section: ResearchSection, filter: ResearchFilter): boolean {
  return filter === "all" || FILTER_SECTIONS[filter].includes(section.id);
}

export interface FilterGroup {
  id:    Exclude<ResearchFilter, "all">;
  title: string;
  note:  string;
  items: MyResearchItem[];
}

// Empty on purpose: the headings say it (IR-1306).
const GROUP_NOTES: Record<FilterGroup["id"], string> = { waiting: "", review: "", drafts: "", finished: "" };

/** The holder-level sections still decide order inside a group; empty groups are left out. */
export function groupByFilter(items: readonly MyResearchItem[]): FilterGroup[] {
  const sections = groupResearch(items);
  return RESEARCH_FILTERS.flatMap(({ value, label }) => {
    if (value === "all") return [];
    const found = sections.filter((s) => FILTER_SECTIONS[value].includes(s.id)).flatMap((s) => s.items);
    return found.length ? [{ id: value, title: label, note: GROUP_NOTES[value], items: found }] : [];
  });
}
