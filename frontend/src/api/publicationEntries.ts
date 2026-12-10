/**
 * "Also published in" (IR-1387, ADR-076): where else a paper appeared. Its
 * owners add entries; RDCO checks each before anyone else sees it.
 *
 *   GET    /records/<id>/external-publications/   the paper's entries (all of them to owners and RDCO)
 *   POST   /records/<id>/external-publications/   an owner adds one, waiting for RDCO
 *   PATCH  /records/publication-entries/<id>/     an owner's change waits; RDCO's stands
 *   DELETE /records/publication-entries/<id>/     an owner or RDCO removes it
 *   GET    /records/publication-entries/          RDCO's queue
 *   POST   /records/publication-entries/<id>/approve/ | decline/ {reason}
 */
import { apiClient } from "./client";

export type EntryKind = "journal" | "conference" | "repository";
export type EntryLevel = "" | "local" | "national" | "international";

/** What an owner types. A DOI or a link, at least one. */
export interface EntryFields {
  kind: EntryKind;
  venue: string;
  year: number;
  doi: string;
  url: string;
  level: EntryLevel;
}

export interface EntryShown extends EntryFields {
  kind_label: string;
  level_label: string;
}

/** An entry as the public reads it, or, with `state`, as owners and RDCO do. */
export interface PublicationEntry extends EntryShown {
  id: number;
  /** `with_submission`: added while the paper was a draft; public once the paper is (IR-1412). */
  state?: "waiting" | "approved" | "declined" | "with_submission";
  state_label?: string;
  /** An owner's change to an approved entry, waiting for RDCO. */
  proposed?: EntryShown | null;
  decline_reason?: string | null;
  waiting?: boolean;
}

export interface QueuedEntry extends PublicationEntry {
  record: { id: number; title: string };
  added_by: string | null;
  created_at: string;
}

export const KIND_LABELS: Record<EntryKind, string> = {
  journal: "Journal",
  conference: "Conference proceedings",
  repository: "Repository / index",
};

export const LEVEL_LABELS: Record<Exclude<EntryLevel, "">, string> = {
  local: "Local",
  national: "National",
  international: "International",
};

/** A DOI as a link readers can follow. */
export const doiHref = (doi: string) => `https://doi.org/${doi}`;

export const publicationEntriesApi = {
  list: (recordId: number, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<PublicationEntry[]>(`/records/${recordId}/external-publications/`, { signal: options.signal }),
  add: (recordId: number, fields: EntryFields) =>
    apiClient.post<PublicationEntry>(`/records/${recordId}/external-publications/`, fields),
  edit: (id: number, fields: EntryFields) =>
    apiClient.patch<PublicationEntry>(`/records/publication-entries/${id}/`, fields),
  remove: (id: number) => apiClient.delete(`/records/publication-entries/${id}/`),
  queue: (options: { signal?: AbortSignal } = {}) =>
    apiClient.get<QueuedEntry[]>("/records/publication-entries/", { signal: options.signal }),
  approve: (id: number) => apiClient.post<PublicationEntry>(`/records/publication-entries/${id}/approve/`, {}),
  decline: (id: number, reason: string) =>
    apiClient.post<PublicationEntry>(`/records/publication-entries/${id}/decline/`, { reason }),
};
