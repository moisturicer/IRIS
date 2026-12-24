/**
 * The only module that speaks the IR-696 contract. Signed-in only; a hidden person (suspended, inactive,
 * unapproved, System Admin) answers 404.
 */
import { apiClient } from "./client";
import type { Collaborator, PeopleSearchPage, ProfilePage, ProfilePaper, PublicProfile } from "@/types/people";

export const PROFILE_PAGE_SIZE = { papers: 10, collaborators: 12 } as const;

export interface PeopleSearchParams {
  q?: string;
  page?: number;
  page_size?: number;
  college?: number;
  department?: number;
  role?: string;
}

export const peopleApi = {
  search: (params: PeopleSearchParams) =>
    apiClient.get<PeopleSearchPage>("/users/search/", { params }),

  get: (id: number) => apiClient.get<PublicProfile>(`/users/${id}/profile/`),

  /** Published papers they own, newest first. */
  research: (id: number, page: number) =>
    apiClient.get<ProfilePage<ProfilePaper>>(`/users/${id}/profile/research/`, {
      params: { page, page_size: PROFILE_PAGE_SIZE.papers },
    }),

  /** Published papers they advised, newest first. */
  advised: (id: number, page: number) =>
    apiClient.get<ProfilePage<ProfilePaper>>(`/users/${id}/profile/advised/`, {
      params: { page, page_size: PROFILE_PAGE_SIZE.papers },
    }),

  /** Accounts that shared a published paper with them, most papers shared first. */
  collaborators: (id: number, page: number) =>
    apiClient.get<ProfilePage<Collaborator>>(`/users/${id}/profile/collaborators/`, {
      params: { page, page_size: PROFILE_PAGE_SIZE.collaborators },
    }),
};
