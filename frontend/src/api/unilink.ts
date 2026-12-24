/**
 * UniLink: what a project is missing, and who has it (ADR-082, IR-1454).
 * Every route answers 404 while UniLink is off, and for a submission that
 * isn't yours.
 *
 *   GET    /ai/unilink/submissions/        your own, newest first, paged
 *   POST   /ai/unilink/submissions/        {title, text, ...details} or {proposal}; 202
 *   GET    /ai/unilink/submissions/<id>/   one of your own, with what was found
 *   DELETE /ai/unilink/submissions/<id>/
 */
import type { NewSubmission, Submission, SubmissionRow } from "@/types/unilink";

import { apiClient } from "./client";

const BASE = "/ai/unilink/submissions/";

export interface SubmissionPage {
  results: SubmissionRow[];
  next: string | null;
}

export const unilinkApi = {
  list: (options: { signal?: AbortSignal; params?: { page?: number } } = {}) =>
    apiClient.get<SubmissionPage>(BASE, options),

  get: (id: string, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<Submission>(`${BASE}${id}/`, options),

  submit: (body: NewSubmission) => apiClient.post<SubmissionRow>(BASE, body),

  remove: (id: string) => apiClient.delete(`${BASE}${id}/`),
};
