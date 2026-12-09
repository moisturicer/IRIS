/**
 * RDCO's Setup: each record type's Requirements, Templates and description
 * (ADR-063, IR-971). Every Setup route is RDCO-only on the server; Template
 * downloads are open to anyone signed in and always arrive as a file.
 *
 *   GET    /documents/setup/record-types/
 *   POST   /documents/setup/record-types/                          {name, description?}  (IR-1380)
 *   PATCH  /documents/setup/record-types/<id>/                     {description?, manuscript_description?, name?, retired?}
 *   PUT    /documents/setup/record-types/<id>/manuscript-template/ multipart `file`
 *   DELETE /documents/setup/record-types/<id>/manuscript-template/
 *   POST   /documents/setup/record-types/<id>/requirements/        {name, is_required, description}
 *   PUT    /documents/setup/record-types/<id>/requirements/order/  {order: [ids]}
 *   PATCH  /documents/setup/requirements/<id>/                     {name?, is_required?, description?}
 *   DELETE /documents/setup/requirements/<id>/                     -> {outcome: "hidden" | "deleted"}
 *   PUT    /documents/setup/requirements/<id>/template/            multipart `file`
 *   DELETE /documents/setup/requirements/<id>/template/
 *   GET    /documents/slots/<id>/template/                         a download
 *   GET    /documents/record-types/<id>/manuscript-template/       a download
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
  /** Empty when there is no Template. */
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

/** The file types a Template may be (decision 8), for the file picker. */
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
  /** RDCO's Areas (IR-1397): GET/POST /documents/setup/areas/, PATCH …/<id>/ {name?, retired?}. */
  areas: (options: { signal?: AbortSignal } = {}) =>
    apiClient.get<SetupArea[]>("/documents/setup/areas/", options),
  addArea: (name: string) => apiClient.post<SetupArea>("/documents/setup/areas/", { name }),
  changeArea: (id: number, changes: { name?: string; retired?: boolean }) =>
    apiClient.patch<SetupArea>(`/documents/setup/areas/${id}/`, changes),

  recordTypes: (options: { signal?: AbortSignal } = {}) =>
    apiClient.get<SetupRecordType[]>("/documents/setup/record-types/", options),

  describe: (recordTypeId: number, changes: {
    description?: string; manuscript_description?: string;
    /** A type RDCO added only (IR-1380). */
    name?: string; retired?: boolean;
  }) =>
    apiClient.patch<SetupRecordType>(`/documents/setup/record-types/${recordTypeId}/`, changes),

  /** A record type of RDCO's own, which follows the Thesis / Research rules (IR-1380). */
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
