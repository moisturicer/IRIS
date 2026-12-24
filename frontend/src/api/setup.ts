/**
 * RDCO's Setup: each record type's Requirements, Templates and description (ADR-063). Every Setup route
 * is RDCO-only on the server; Template downloads are open to anyone signed in and always arrive as a file.
 */
import type { IpKind } from "@/types/records";

import { apiClient } from "./client";

export interface SetupRequirement {
  id: number;
  name: string;
  /** A label only: it never blocks submitting (ADR-063 decision 3). */
  is_required: boolean;
  description: string;
  /** Which IP this is a document for, or "" (IR-1356). ITSO files its status on each paper. */
  ip_kind?: IpKind | "";
  position: number;
  template_name: string;
  /** A paper has a file in it, or a request asked for it: removing hides it. */
  in_use: boolean;
}

export interface SetupRecordType {
  id: number;
  name: string;
  description: string;
  /** Proposal, Thesis / Research or Project: never renamed or retired (IR-1380). */
  default: boolean;
  /** RDCO retired it: no new paper may use it; papers already filed keep it. */
  retired: boolean;
  /** The fixed first row (decision 4): always Required, never removable. */
  manuscript: { description: string; template_name: string };
  requirements: SetupRequirement[];
}

export type RequirementFields = Pick<SetupRequirement, "name" | "is_required" | "description" | "ip_kind">;

/** Decision 8, for the file picker. */
export const TEMPLATE_ACCEPT = ".pdf,.doc,.docx,.odt,.xls,.xlsx,.ods,.png,.jpg,.jpeg";

function fileForm(file: File): FormData {
  const fd = new FormData();
  fd.append("file", file);
  return fd;
}

const multipart = { headers: { "Content-Type": "multipart/form-data" } };

/** An Area as Setup shows it (IR-1397): how many papers and Calls carry it. */
export interface SetupArea {
  id: number;
  name: string;
  retired: boolean;
  papers: number;
  calls: number;
}

export const setupApi = {
  areas: (options: { signal?: AbortSignal } = {}) =>
    apiClient.get<SetupArea[]>("/documents/setup/areas/", options),
  addArea: (name: string) => apiClient.post<SetupArea>("/documents/setup/areas/", { name }),
  changeArea: (id: number, changes: { name?: string; retired?: boolean }) =>
    apiClient.patch<SetupArea>(`/documents/setup/areas/${id}/`, changes),

  recordTypes: (options: { signal?: AbortSignal } = {}) =>
    apiClient.get<SetupRecordType[]>("/documents/setup/record-types/", options),

  describe: (recordTypeId: number, changes: {
    description?: string; manuscript_description?: string;
    /** Only a type RDCO added (IR-1380). */
    name?: string; retired?: boolean;
  }) =>
    apiClient.patch<SetupRecordType>(`/documents/setup/record-types/${recordTypeId}/`, changes),

  /** Follows the Thesis / Research rules (IR-1380). */
  addRecordType: (fields: { name: string; description?: string }) =>
    apiClient.post<SetupRecordType>("/documents/setup/record-types/", fields),

  setManuscriptTemplate: (recordTypeId: number, file: File) =>
    apiClient.put<SetupRecordType>(
      `/documents/setup/record-types/${recordTypeId}/manuscript-template/`, fileForm(file), multipart,
    ),

  removeManuscriptTemplate: (recordTypeId: number) =>
    apiClient.delete(`/documents/setup/record-types/${recordTypeId}/manuscript-template/`),

  addRequirement: (recordTypeId: number, fields: RequirementFields) =>
    apiClient.post<SetupRequirement>(`/documents/setup/record-types/${recordTypeId}/requirements/`, fields),

  reorder: (recordTypeId: number, order: number[]) =>
    apiClient.put<SetupRecordType>(`/documents/setup/record-types/${recordTypeId}/requirements/order/`, { order }),

  editRequirement: (id: number, changes: Partial<RequirementFields>) =>
    apiClient.patch<SetupRequirement>(`/documents/setup/requirements/${id}/`, changes),

  removeRequirement: (id: number) =>
    apiClient.delete<{ outcome: "hidden" | "deleted" }>(`/documents/setup/requirements/${id}/`),

  setTemplate: (id: number, file: File) =>
    apiClient.put<SetupRequirement>(`/documents/setup/requirements/${id}/template/`, fileForm(file), multipart),

  removeTemplate: (id: number) => apiClient.delete(`/documents/setup/requirements/${id}/template/`),

  downloadTemplate: (slotId: number) =>
    apiClient.get<Blob>(`/documents/slots/${slotId}/template/`, { responseType: "blob" }),

  downloadManuscriptTemplate: (recordTypeId: number) =>
    apiClient.get<Blob>(`/documents/record-types/${recordTypeId}/manuscript-template/`, { responseType: "blob" }),
};
