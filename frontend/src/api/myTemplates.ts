/**
 * My Templates: an Adviser's own proposal Templates (ADR-063 decision 8). The `my-templates/` routes are
 * the Adviser's alone; the shown list is read through `api/guidelines.ts`.
 */
import { apiClient } from "./client";

export interface MyTemplate {
  id: number;
  title: string;
  /** Plain text; line breaks kept, links made clickable (decision 10). */
  description: string;
  file_name: string;
  position: number;
  updated_at: string;
}

export type TemplateFields = Pick<MyTemplate, "title" | "description">;

const multipart = { headers: { "Content-Type": "multipart/form-data" } };

export const myTemplatesApi = {
  list: (options: { signal?: AbortSignal } = {}) =>
    apiClient.get<MyTemplate[]>("/documents/my-templates/", options),

  add: (fields: TemplateFields, file: File) => {
    const fd = new FormData();
    fd.append("title", fields.title);
    fd.append("description", fields.description);
    fd.append("file", file);
    return apiClient.post<MyTemplate>("/documents/my-templates/", fd, multipart);
  },

  edit: (id: number, fields: TemplateFields) =>
    apiClient.patch<MyTemplate>(`/documents/my-templates/${id}/`, fields),

  replaceFile: (id: number, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiClient.patch<MyTemplate>(`/documents/my-templates/${id}/`, fd, multipart);
  },

  reorder: (order: number[]) =>
    apiClient.put<{ order: number[] }>("/documents/my-templates/order/", { order }),

  remove: (id: number) => apiClient.delete(`/documents/my-templates/${id}/`),

  downloadOwn: (id: number) =>
    apiClient.get<Blob>(`/documents/my-templates/${id}/file/`, { responseType: "blob" }),
};
