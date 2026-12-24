import { apiClient } from "./client";
import { once } from "./referenceLists";
import type { AdviserOption, User, UserListItem, RoleRequest } from "@/types/auth";
import type { NoticeAnswer } from "@/types/notice";

interface College    { id: number; name: string; code: string; }
interface Department { id: number; name: string; code: string; college: number; college_name: string; }
interface Course     { id: number; name: string; department: number; }
interface PaginatedResponse<T> { count: number; next?: string | null; results: T[]; }

export interface ActiveSession {
  jti:        string;
  user_id:    number;
  user_email: string | null;
  user_name:  string | null;
  created_at: string;
  expires_at: string;
}

/** What stops an account deletion being confirmed (ADR-051 §9). */
export interface DeletionBlocker {
  kind:    "sole_owner_in_review" | "open_review";
  record:  number;
  title:   string;
  message: string;
}

export interface AccountDeletionRequest {
  id:         number;
  status:     "pending" | "approved" | "declined" | "cancelled";
  created_at: string;
  decided_at: string | null;
  reason:     string;
  user:       { id: number; name: string; email: string; role: string };
  blockers:   DeletionBlocker[];
  capabilities: { can_confirm: boolean; can_reject: boolean };
}

export interface MyDeletionRequest {
  id:         number;
  status:     "pending" | "approved" | "declined" | "cancelled";
  created_at: string;
  decided_at: string | null;
  reason:     string;
  can_cancel: boolean;
  /** Empty once the request isn't pending. */
  blockers:   DeletionBlocker[];
}

/** Only the System Admin reads or changes these. */
export interface SystemSetting {
  key:        string;
  value:      string;
  updated_by: number | null;
  updated_at: string;
}

export interface RetentionPreview {
  key:   string;
  /** Null when the period is blank, which erases nothing. */
  days:  number | null;
  count: number;
}

export const accountsApi = {
  listUsers:  (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<User>>("/users/", { params }),

  /** List all active Adviser-role users — usable by any authenticated user. */
  listAdvisers: () =>
    apiClient.get<PaginatedResponse<AdviserOption>>("/users/advisers/"),

  /** Same endpoint as `listUsers`, narrower return type. */
  userList:   (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<UserListItem>>("/users/", { params }),

  getUser:    (id: number) =>
    apiClient.get<User>(`/users/${id}/`),

  setRole:    (id: number, roleName: string) =>
    apiClient.patch(`/users/${id}/role/`, { role_name: roleName }),

  /** Legacy alias -- role by numeric ID */
  changeRole: (id: number, role: number) =>
    apiClient.patch(`/users/${id}/role/`, { role }),

  /** RDCO only; refused for anyone without an office role (ADR-032 §4). */
  setCoordinator: (id: number, isCoordinator: boolean) =>
    apiClient.patch<User>(`/users/${id}/coordinator/`, { is_office_coordinator: isCoordinator }),

  setLocked:  (id: number, locked: boolean) =>
    apiClient.patch(`/users/${id}/lock/`, { is_locked: locked }),

  lockedUsers: () => apiClient.get<User[]>("/users/locked/"),
  unlockUser:  (id: number) => apiClient.post(`/users/${id}/unlock/`),

  // System Admin only (ADR-051 §8-§9).
  deletionRequests: (opts?: { signal?: AbortSignal; page?: number }) =>
    apiClient.get<PaginatedResponse<AccountDeletionRequest>>("/users/deletion-requests/", {
      params: opts?.page ? { page: opts.page } : undefined,
      signal: opts?.signal,
    }),
  confirmDeletion: (id: number) =>
    apiClient.post<AccountDeletionRequest>(`/users/deletion-requests/${id}/confirm/`, {}),
  rejectDeletion: (id: number, reason: string) =>
    apiClient.post<AccountDeletionRequest>(`/users/deletion-requests/${id}/reject/`, { reason }),
  // Open even while the data notice is unanswered (ADR-054 decision 3).
  requestMyDeletion: () =>
    apiClient.post<{ request: MyDeletionRequest }>("/users/me/deletion-request/", {}),
  /** `null` if they never made one. */
  myDeletionRequest: (opts?: { signal?: AbortSignal }) =>
    apiClient.get<{ request: MyDeletionRequest | null }>("/users/me/deletion-request/", { signal: opts?.signal }),
  cancelMyDeletion: () =>
    apiClient.delete<{ request: MyDeletionRequest }>("/users/me/deletion-request/"),

  /** A No becoming a Yes needs `papers`; the server refuses it otherwise (ADR-054 decisions 11-13). */
  changeAiAnswer: (data: { ai_consent: boolean; papers?: "all" | "from_now" }) =>
    apiClient.post<{ answer: NoticeAnswer; changed: boolean; papers_updated: number }>("/users/me/ai-answer/", data),

  /** Idempotent; the server answers 400 for an unknown key. */
  markTourSeen: (key: string) =>
    apiClient.post<{ tours_seen: string[] }>(`/users/me/tours/${encodeURIComponent(key)}/`, {}),

  setToursOff: (off: boolean) =>
    apiClient.put<{ tours_off: boolean }>("/users/me/tours-off/", { off }),

  downloadMyData: () => apiClient.get<Blob>("/users/me/data/", { responseType: "blob" }),

  roleRequests:  (opts?: { signal?: AbortSignal; page?: number }) =>
    apiClient.get<PaginatedResponse<RoleRequest>>("/users/role-requests/", {
      params: opts?.page ? { page: opts.page } : undefined,
      signal: opts?.signal,
    }),
  decideRequest: (id: number, action: "approve" | "decline") =>
    apiClient.patch<RoleRequest>(`/users/role-requests/${id}/`, { action }),

  // Reference lists: one request per session (IR-1249).
  colleges:    ()                   => once("colleges", () => apiClient.get<PaginatedResponse<College>>("/colleges/")),
  departments: (collegeId?: number) => apiClient.get<PaginatedResponse<Department>>("/departments/", { params: collegeId ? { college: collegeId } : {} }),
  courses:     (deptId?: number)    => apiClient.get<PaginatedResponse<Course>>("/courses/", { params: deptId ? { department: deptId } : {} }),

  getSetting:    (key: string, opts?: { signal?: AbortSignal }) =>
    apiClient.get<SystemSetting>(`/settings/${key}/`, { signal: opts?.signal }),
  updateSetting: (key: string, value: string) => apiClient.patch<SystemSetting>(`/settings/${key}/`, { value }),
  /** Reads only. */
  retentionPreview: (key: string, days: string) =>
    apiClient.get<RetentionPreview>(`/settings/${key}/erasure-preview/`, { params: { days } }),

  sessions:      () => apiClient.get<ActiveSession[]>("/users/sessions/"),
  revokeSession: (jti: string) => apiClient.delete(`/users/sessions/${jti}/`),
};
