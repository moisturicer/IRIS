import { apiClient } from "./client";

export interface UploadedImage { id: string; width: number; height: number }

/** Images a reader attaches to a question (IR-1444, ADR-080). Only their owner can read them. */
export const attachmentsApi = {
  upload: (file: File) => {
    const form = new FormData();
    form.append("image", file);
    return apiClient.post<UploadedImage>("/ai/attachments/", form, { headers: { "Content-Type": "multipart/form-data" } });
  },
  image: (id: string, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<Blob>(`/ai/attachments/${encodeURIComponent(id)}/`, { responseType: "blob", signal: options.signal }),
  /** Only while unsent; a sent image goes with its conversation. */
  remove: (id: string) => apiClient.delete(`/ai/attachments/${encodeURIComponent(id)}/`),
};
