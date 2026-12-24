import { apiClient } from "./client";
import { once } from "./referenceLists";
import type {
  IpDocument, IpFiling,
  RecordListItem, RecordDetail, RecordFormData, MyResearchItem, RecordEmbargo, ProposalSummary, ProposalVisibility,
  IpReleaseResult,
  Classification, PSCEDClassification, RecordType,
  DownloadRequest, ReaderDownloadRequest, DeleteRequest, RecordTracker, ReviewComment, MentionedPerson,
  ThreadSeverity, ThreadAnchor, FinishReviewRequest, ReviewCommentKind,
  DocumentRequest, DocumentRequestItemInput,
  DocumentRequestSlot, DecisionOutcome, Party, RouteOptions, RouteRequest,
  DiscoverInterests, ForYouPage, MetadataSuggestions, VersionComparisonPayload, ResponseLetter,
  PublicComment, PublicCommentReportReason, PublicCommentsResponse,
} from "@/types/records";
import type { SemanticSearchResult } from "@/types/ai";
import type { PaperFound } from "@/types/unilink";

export interface ManuscriptMatch {
  id: number;
  title: string;
  url: string;
  action: "resume_draft" | "open_record";
  reason?: "same_title" | "similar_title_and_author";
}

interface PaginatedResponse<T> {
  count:    number;
  next:     string | null;
  previous: string | null;
  results:  T[];
}

/** A paper's owners after an act that changes them, the Contact person first (`rdco_acts.owners_payload`). */
interface OwnersAnswer {
  owners: { id: number; name: string; is_primary: boolean }[];
}

/** The Delete requests tabs' counts (IR-1138). */
export interface DeleteRequestCounts {
  pending:  number;
  approved: number;
  declined: number;
  all:      number;
}

/** One row of an import check (IR-1138). Empty `problems` means the row would be imported. */
export interface ImportCheckRow {
  row:       number;
  title:     string;
  file_name: string;
  problems:  string[];
}

/** What `import_excel` answers: a log and counts, or, for a check, every row. */
export interface ImportAnswer {
  log?:         string;
  created?:     number;
  skipped?:     number;
  check?:       true;
  rows?:        ImportCheckRow[];
  ok?:          number;
  errors?:      string[];
  unused_pdfs?: string[];
}

export const recordsApi = {
  // Published records (paginated, filterable)
  list:           (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<RecordListItem>>("/records/", { params }),

  // Discover's filter choices over the whole catalogue `list` serves (IR-560).
  facets:         () => apiClient.get<{ years: number[] }>("/records/facets/"),
  interests:      () => apiClient.get<DiscoverInterests>("/records/interests/"),
  updateInterests:(body: { classification_ids: number[]; psced_ids: number[] }) =>
    apiClient.put<DiscoverInterests>("/records/interests/", body),
  forYou:         (cursor?: string, params?: Record<string, unknown>) =>
    apiClient.get<ForYouPage>("/records/for-you/", { params: { ...params, ...(cursor ? { cursor } : {}) } }),
  // For you feedback, owned by the signed-in account (IR-576).
  notInterested:  (id: number) => apiClient.post(`/records/${id}/not-interested/`),
  undoNotInterested: (id: number) => apiClient.delete(`/records/${id}/not-interested/`),
  resetInterests: () => apiClient.delete<DiscoverInterests>("/records/interests/"),

  // My Library's *My research* list -- a plain array, not paginated, of
  // the narrow rows `MyResearchSerializer` returns (IR-410).
  mine:           (params?: Record<string, unknown>) =>
    apiClient.get<MyResearchItem[]>("/records/mine/", { params }),

  detail:         (id: number) => apiClient.get<RecordDetail>(`/records/${id}/`),
  continueAs: (id: number, recordType: number) =>
    apiClient.post<RecordDetail>(`/records/${id}/continue-as/`, { record_type: recordType }),
  /**
   * Related institutional works. The backend reuses the Ask IRIS retrieval
   * service, so this returns the retrieval shape (RetrievedSource.as_dict()),
   * not a RecordListItem.
   */
  tracker:        (id: number) => apiClient.get<RecordTracker>(`/records/${id}/tracker/`),
  /**
   * A participant comments in the review discussion, or replies to a comment
   * (ADR-032 §7, IR-419). The timeline reads it back from the tracker.
   */
  postReviewComment: (
    id: number,
    body: {
      body: string; reply_to?: number; severity?: ThreadSeverity; anchor?: ThreadAnchor; suggestion?: string;
      /** Account ids of the people it mentions (IR-877). */
      mentions?: number[];
      /** Conversation's `discussion`, or a `thread` (the server's default). A reply takes its parent's. */
      kind?: ReviewCommentKind;
      /** A seated reviewer's thread is sent now rather than saved as a draft (IR-1194). */
      post_now?: boolean;
      /** A reviewer's thread on a supporting document's upload, as a whole (IR-1204). */
      document?: number;
    },
  ) => apiClient.post<ReviewComment>(`/records/${id}/review-comments/`, body),
  /**
   * Its author edits a comment; a changed body is marked edited. `mentions`,
   * when sent, replaces whom it mentions; someone new is notified once (IR-877).
   */
  editReviewComment: (id: number, commentId: number, body: { body: string; mentions?: number[] }) =>
    apiClient.patch<ReviewComment>(`/records/${id}/review-comments/${commentId}/`, body),
  /** Whom the caller may mention in this record's review discussion (IR-877). */
  reviewMentionable: (id: number) =>
    apiClient.get<{ results: MentionedPerson[] }>(`/records/${id}/review-mentionable/`),
  /**
   * Every comment the viewer may see, oldest first: every sent one and their
   * own drafts (ADR-032 §7, IR-874). A 404 to anyone who may not read the review.
   */
  reviewComments: (id: number) =>
    apiClient.get<ReviewComment[]>(`/records/${id}/review-comments/`),
  /** Its writer discards a draft (*Discard*). A sent comment stays. */
  deleteReviewComment: (id: number, commentId: number) =>
    apiClient.delete<void>(`/records/${id}/review-comments/${commentId}/`),
  /** A thread's acts (IR-874); each answers with the thread as the viewer now sees it. */
  changeThreadSeverity: (id: number, threadId: number, severity: ThreadSeverity) =>
    apiClient.post<ReviewComment>(`/records/${id}/review-comments/${threadId}/severity/`, { severity }),
  resolveThread: (id: number, threadId: number) =>
    apiClient.post<ReviewComment>(`/records/${id}/review-comments/${threadId}/resolve/`, {}),
  reopenThread: (id: number, threadId: number) =>
    apiClient.post<ReviewComment>(`/records/${id}/review-comments/${threadId}/reopen/`, {}),
  /** Its writer sends one draft thread on its own, outside any review round (IR-1194). */
  postThread: (id: number, threadId: number) =>
    apiClient.post<ReviewComment>(`/records/${id}/review-comments/${threadId}/post/`, {}),
  /** An owner answers a reviewer's thread: Addressed, saying where, or Declined, with a reason. */
  answerThread: (id: number, threadId: number, body: { answer: "addressed" | "declined"; note: string }) =>
    apiClient.post<ReviewComment>(`/records/${id}/review-comments/${threadId}/answer/`, body),
  /**
   * The response to reviewers each Version was submitted with, newest first,
   * frozen then (ADR-032 §7, IR-876). The viewer's own party comes first.
   */
  responseLetters: (id: number) =>
    apiClient.get<ResponseLetter[]>(`/records/${id}/response-letters/`),
  /**
   * A Seat holder sends their drafts with a summary and a verdict, in one act
   * (ADR-032 §7, IR-874). Each verdict keeps its own service's refusals; a
   * Decision's stale token is a 409. Answers with the tracker.
   */
  finishReview: (id: number, body: FinishReviewRequest) =>
    apiClient.post<RecordTracker>(`/records/${id}/finish-review/`, body),

  /** Public comments on a published paper (ADR-032 §7, IR-690). */
  publicComments: (id: number) =>
    apiClient.get<PublicCommentsResponse>(`/records/${id}/comments/`),
  postPublicComment: (id: number, body: { body: string; reply_to?: number }) =>
    apiClient.post<PublicComment>(`/records/${id}/comments/`, body),
  editPublicComment: (id: number, commentId: number, body: { body: string }) =>
    apiClient.patch<PublicComment>(`/records/${id}/comments/${commentId}/`, body),
  deletePublicComment: (id: number, commentId: number) =>
    apiClient.delete<void>(`/records/${id}/comments/${commentId}/`),
  reportPublicComment: (
    id: number,
    commentId: number,
    body: { reason: PublicCommentReportReason; note?: string },
  ) => apiClient.post<void>(`/records/${id}/comments/${commentId}/reports/`, body),

  /** Document requests on a record, oldest first (ADR-022 §5, IR-262). */
  documentRequests: (id: number) =>
    apiClient.get<DocumentRequest[]>(`/records/${id}/document-requests/`),
  /** A holder asks the owner for documents. `party` only when holding two. */
  /**
   * A holder asks the owner for documents. `templates` maps an item's index to
   * a file sent as that item's Template (IR-1381); with any, the body goes as
   * multipart, `items` as JSON beside each `template_<index>`.
   */
  createDocumentRequest: (
    id: number,
    body: { message: string; items: DocumentRequestItemInput[]; party?: Party },
    templates: Map<number, File> = new Map(),
  ) => {
    if (templates.size === 0) {
      return apiClient.post<DocumentRequest>(`/records/${id}/document-requests/`, body);
    }
    const fd = new FormData();
    fd.append("message", body.message);
    fd.append("items", JSON.stringify(body.items));
    if (body.party) fd.append("party", body.party);
    templates.forEach((file, index) => fd.append(`template_${index}`, file));
    return apiClient.post<DocumentRequest>(`/records/${id}/document-requests/`, fd, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  /** The requester's own Template on one requested document (IR-1381). */
  documentRequestTemplate: (itemId: number) =>
    apiClient.get<Blob>(`/document-requests/items/${itemId}/template/`, { responseType: "blob" }),
  /** The requesting party withdraws an open request (IR-263). No reason is recorded. */
  withdrawDocumentRequest: (requestId: number) =>
    apiClient.patch<DocumentRequest>(`/document-requests/${requestId}/`, { action: "withdraw" }),
  /** The routing dialog's picklist: offices, their members, the author's hints (IR-261). */
  routeOptions: (id: number) => apiClient.get<RouteOptions>(`/records/${id}/route-options/`),
  /** The Adviser accepts and routes to offices (ADR-032 §3). Answers with the tracker. */
  acceptAndRoute: (id: number, body: RouteRequest) =>
    apiClient.post<RecordTracker>(`/records/${id}/accept-and-route/`, body),
  /** A seat holder routes onward; their own review continues (ADR-032 §4). */
  route: (id: number, body: RouteRequest) =>
    apiClient.post<RecordTracker>(`/records/${id}/route/`, body),
  /**
   * The Adviser or RDCO decides the record (ADR-032 §3, IR-270). A reject
   * needs a comment, its reason. `token` is record detail's `decision.token`;
   * a record that changed since is refused with a 409 carrying the fresh
   * `decision`. Answers with the tracker.
   */
  decide: (id: number, body: { outcome: DecisionOutcome; comment: string; token: string }) =>
    apiClient.post<RecordTracker>(`/records/${id}/decide/`, body),
  /**
   * A holder of an opened seat asks the owners for a revision, with a reason
   * (ADR-032 §5, IR-272). Nothing can be decided until the owner answers it.
   */
  requestRevision: (id: number, body: { reason: string }) =>
    apiClient.post<RecordTracker>(`/records/${id}/request-revision/`, body),
  /** A seat holder of the party that asked withdraws its open revision request (IR-272). */
  withdrawRevisionRequest: (id: number, requestId: number) =>
    apiClient.post<RecordTracker>(`/records/${id}/revision-requests/${requestId}/withdraw/`),
  /**
   * An owner answers every open revision request with the record's next
   * version (ADR-032 §5, IR-273). Only the parties that asked review it again.
   */
  submitNewVersion: (id: number) =>
    apiClient.post<RecordTracker>(`/records/${id}/new-version/`),
  /** *Submit added documents* (ADR-022 Amendment 8, IR-1322): send every held upload. */
  sendDocuments: (id: number) =>
    apiClient.post<{ sent: number; requests_fulfilled: number }>(`/records/${id}/documents/send/`),
  /** The picklist: the record type's upload slots. */
  documentRequestSlots: (id: number) =>
    apiClient.get<DocumentRequestSlot[]>(`/records/${id}/document-requests/slots/`),
  similar:        (id: number) =>
    // `state` says why the list is the length it is (IR-568); a 503 carries
    // `unavailable`. Absent on an older server, so readers must not require it.
    apiClient.get<{
      state?: "ready" | "no_matches" | "not_indexed" | "incompatible" | "unavailable";
      results: SemanticSearchResult[];
    }>(`/records/${id}/similar/`),
  /**
   * The manuscript's own title and abstract, read from its extracted structure
   * (IR-406), for the Publish dialog's prefill (IR-409). Owner-only; anyone
   * else gets a 404. No model and no vendor call, so polling it is free.
   */
  metadataSuggestions: (id: number) =>
    apiClient.get<MetadataSuggestions>(`/records/${id}/metadata-suggestions/`),
  /** Read a failed manuscript again. 409 when the manuscript has changed since. */
  retryExtraction: (id: number, manuscriptRevision: string | null) =>
    apiClient.post<MetadataSuggestions>(`/records/${id}/retry-extraction/`, { manuscript_revision: manuscriptRevision }),
  /**
   * The Novelty check (IR-312): published work close to this Proposal.
   * Owner-only; anyone else gets a 404. `checked` is false when no comparison
   * ran (not indexed yet); `threshold` is the similarity a match had to reach.
   */
  relatedResearch: (id: number) =>
    apiClient.get<{ checked: boolean; results: SemanticSearchResult[]; threshold: number }>(
      `/records/${id}/related-research/`,
    ),
  create:         (data: RecordFormData) => apiClient.post<RecordDetail>("/records/", data),
  update:         (id: number, data: Partial<RecordFormData>) => apiClient.patch<RecordDetail>(`/records/${id}/`, data),
  /**
   * The manuscript itself. `abstract_file` is a plain FileField on Record,
   * separate from the per-type UploadSlot/RecordUpload system — no seeded
   * slot is named "manuscript" for any record type, so this is the only way
   * to attach it.
   *
   * `onProgress` gets 0–100 as the bytes go up, and `signal` cancels the
   * upload (IR-408: Publish shows progress and lets the author stop it).
   */
  uploadManuscript: (
    id: number,
    file: File,
    options: { onProgress?: (percent: number) => void; signal?: AbortSignal } = {},
  ) => {
    const fd = new FormData();
    fd.append("abstract_file", file);
    return apiClient.patch<RecordDetail>(`/records/${id}/`, fd, {
      headers: { "Content-Type": "multipart/form-data" },
      signal: options.signal,
      onUploadProgress: (event) => {
        const total = event.total ?? file.size;
        if (options.onProgress && total > 0) options.onProgress((event.loaded / total) * 100);
      },
    });
  },
  /**
   * The manuscript's own bytes, for the in-app PDF reader (IR-334, IR-335).
   * Through `apiClient` rather than a plain `<a href>`: `/records/<id>/
   * manuscript/` requires `IsAuthenticated`, and a bare anchor navigation
   * carries no `Authorization` header — the bearer token lives in memory, not
   * a cookie. `responseType: "blob"` so the reader can make one object URL
   * do double duty: `Blob.arrayBuffer()` feeds pdf.js, and the same URL
   * backs a "download"/"open in new tab" link with no second request.
   */
  manuscriptBlob: (id: number, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<Blob>(`/records/${id}/manuscript/`, { responseType: "blob", signal: options.signal }),
  /**
   * The small first-page image beside a Discover row (IR-1241), instead of
   * the whole manuscript. A blob through `apiClient` for the same reason as
   * `manuscriptBlob`: the bearer token is in memory, so a bare `<img src>`
   * could not authenticate. 200 is the WebP; 202 means a worker is still
   * drawing it; 404 (`no_manuscript`, `first_page_unavailable`) means there
   * is none. Writes no audit event, unlike `manuscriptBlob`.
   */
  firstPage: (id: number, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<Blob>(`/records/${id}/first-page/`, { responseType: "blob", signal: options.signal }),
  /** The paper's captioned figures, to match an answer against (IR-293). */
  figures: (id: number) =>
    apiClient.get<{ id: number; page: number; caption: string }[]>(`/records/${id}/figures/`),
  /** One figure's image, as a blob for the same reason as `manuscriptBlob`. */
  figureImage: (id: number, figureId: number, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<Blob>(`/records/${id}/figures/${figureId}/`, { responseType: "blob", signal: options.signal }),
  /**
   * An earlier version's manuscript (IR-416), fetched the same way and for
   * the same reason. Participants only: anyone else gets a 404.
   */
  versionManuscriptBlob: (id: number, version: number, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<Blob>(`/records/${id}/versions/${version}/manuscript/`, {
      responseType: "blob",
      signal: options.signal,
    }),
  /**
   * A saved copy of the paper (IR-675, IR-676): marked with who it was made
   * for, and refused with a 403 `code` unless the viewer is exempt or holds a
   * live grant. Every saved copy goes through here, never the reader's bytes.
   */
  downloadCopy:   (id: number) =>
    apiClient.get<Blob>(`/records/${id}/download/`, { responseType: "blob" }),
  /**
   * Two Versions compared (ADR-058 §3, IR-873). Without a pair, the server
   * picks this reviewer's last finished Version → latest. A 400 says why a
   * pair can't be compared.
   */
  compareVersions: (id: number, pair?: { from: number; to: number }, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<VersionComparisonPayload>(`/records/${id}/versions/compare/`, { params: pair, signal: options.signal }),
  /**
   * Tick or untick one compared section as viewed, for the caller alone
   * (IR-877). `side` is the later Version's, or the earlier one's for a
   * section the later Version removed. The mark follows the section's text.
   */
  markSectionViewed: (id: number, body: { from: number; to: number; side: "from" | "to"; key: string; viewed: boolean }) =>
    apiClient.post<{ viewed: boolean }>(`/records/${id}/versions/compare/viewed/`, body),
  delete:         (id: number) => apiClient.delete(`/records/${id}/`),
  // Submitting asks no consent (ADR-054, IR-791): the paper carries its Contact
  // person's AI answer from the moment its draft was created.
  submit:         (id: number) =>
    apiClient.post<{ detail: string }>(`/records/${id}/submit/`),
  duplicateMatches: (id: number) =>
    apiClient.get<{ exact: ManuscriptMatch[]; likely: ManuscriptMatch[]; acknowledged: boolean }>(`/records/${id}/duplicate-matches/`),
  acknowledgeDuplicates: (id: number, candidateIds: number[]) =>
    apiClient.post<{ acknowledged: boolean; matches: ManuscriptMatch[] }>(`/records/${id}/acknowledge-duplicates/`, { candidate_ids: candidateIds }),
  // Every paper starts embargoed; after submission the Adviser or RDCO date or
  // release it, and ITSO releases an IP mark (ADR-052 §5, §6, §11, IR-882, IR-1355).
  setEmbargo:     (id: number, until: string) =>
    apiClient.post<RecordEmbargo>(`/records/${id}/embargo-set/`, { embargoed_until: until }),
  releaseEmbargo: (id: number) => apiClient.post<RecordEmbargo>(`/records/${id}/embargo-release/`),
  releaseIp:      (id: number) => apiClient.post<IpReleaseResult>(`/records/${id}/ip-release/`),
  /** RDCO publishes an Unlisted paper once its embargo is released (IR-878). */
  publishUnlisted:(id: number, note: string) =>
    apiClient.post(`/records/${id}/publish-unlisted/`, { note }),
  // RDCO's acts on a paper in review (ADR-051 §10, IR-797/IR-798).
  replaceAdviser: (id: number, adviser: number, reason: string) =>
    apiClient.post<{ adviser: { id: number; name: string }; seat: number }>(
      `/records/${id}/replace-adviser/`, { adviser, reason },
    ),
  /** RDCO adds an owner: the account the name picker chose (IR-1386), or by email. */
  addOwner:       (id: number, who: { user: number } | { email: string }) =>
    apiClient.post<OwnersAnswer>(`/records/${id}/add-owner/`, who),
  /** Any owner names another owner, by their user id, the Contact person (ADR-051 decision 27, IR-801). */
  changeContactPerson: (id: number, ownerUserId: number) =>
    apiClient.post<OwnersAnswer>(`/records/${id}/contact-person/`, { owner: ownerUserId }),
  /** Open Discoverable Proposals as summary cards, newest first, for any signed-in user (ADR-032 §8). */
  proposals:      (params: { search?: string; classification?: string; page?: number; page_size?: number } = {}) =>
    apiClient.get<PaginatedResponse<ProposalSummary>>("/records/proposals/", { params }),
  /** What UniLink links a record to (IR-1454): papers on an open Proposal, open Proposals' cards on a paper. 404 while UniLink is off. */
  buildOn:        (id: number) =>
    apiClient.get<{ papers?: PaperFound[]; proposals?: { proposal: ProposalSummary }[] }>(`/records/${id}/build-on/`),
  /** An owner lets other users find their Proposal, or stops that at once (ADR-032 §8, IR-1453). */
  setVisibility:  (id: number, value: ProposalVisibility) =>
    apiClient.put<{ proposal_visibility: ProposalVisibility }>(`/records/${id}/visibility/`, { proposal_visibility: value }),
  rdcoWithdraw:   (id: number, reason: string) =>
    apiClient.post<{ id: number; withdrawn: true }>(`/records/${id}/withdraw/`, { reason }),
  incrementAccess:(id: number) => apiClient.post(`/records/${id}/increment_access/`),
  updateTags:     (id: number, tags: { is_ip?: boolean; for_commercialization?: boolean; community_extension?: boolean }) =>
    apiClient.patch(`/records/${id}/tags/`, tags),
  /** A paper's IP documents and where each stands (IR-1356): read as its documents are. */
  ipDocuments:    (id: number, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<IpDocument[]>(`/records/${id}/ip-documents/`, options),
  /** ITSO moves one IP document (IR-1356). */
  setIpStatus:    (id: number, slot: number, state: IpFiling) =>
    apiClient.put<IpDocument>(`/records/${id}/ip-documents/${slot}/`, { state }),
  /**
   * The sheet (.xls, .xlsx or UTF-8 .csv) and the PDFs its File Name column names.
   * With `check`, nothing is written and the answer lists every row (IR-1138).
   */
  importExcel:    (file: File, opts: { pdfs?: File[]; check?: boolean } = {}) => {
    const fd = new FormData();
    fd.append("file", file);
    for (const pdf of opts.pdfs ?? []) fd.append("pdfs", pdf);
    if (opts.check) fd.append("check", "1");
    return apiClient.post<ImportAnswer>("/records/import_excel/", fd, { headers: { "Content-Type": "multipart/form-data" } });
  },
  downloadTemplate: () => apiClient.get("/records/download_template/", { responseType: "blob" }),

  // Reference data
  // Reference lists: one request per session (IR-1249). A paged request is not kept.
  classifications: (params?: { page: number }) => params
    ? apiClient.get<PaginatedResponse<Classification>>("/records/classifications/", { params })
    : once("classifications", () => apiClient.get<PaginatedResponse<Classification>>("/records/classifications/")),
  pscedList:       () => once("psced", () => apiClient.get<PaginatedResponse<PSCEDClassification>>("/records/psced-classifications/")),
  recordTypes:     () => once("recordTypes", () => apiClient.get<PaginatedResponse<RecordType>>("/records/record-types/")),

  // Download requests
  requestDownload:         (recordId: number, note: string) =>
    apiClient.post("/records/download-requests/", { record: recordId, note }),
  listDownloadRequests:    (params?: Record<string, unknown>, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<PaginatedResponse<DownloadRequest>>("/records/download-requests/", {
      params,
      signal: options.signal,
    }),
  approveDownloadRequest:  (id: number) =>
    apiClient.post(`/records/download-requests/${id}/approve/`),
  declineDownloadRequest:  (id: number, note: string) =>
    apiClient.post(`/records/download-requests/${id}/decline/`, { note }),
  revokeDownloadRequest:   (id: number, note: string) =>
    apiClient.post<DownloadRequest>(`/records/download-requests/${id}/revoke/`, { note }),
  cancelDownloadRequest:   (id: number) =>
    apiClient.post<DownloadRequest>(`/records/download-requests/${id}/cancel/`),
  /** The signed-in reader's own requests, newest first (IR-743). */
  myDownloadRequests:      () =>
    apiClient.get<ReaderDownloadRequest[]>("/records/download-requests/mine/"),

  // Delete requests: raised by `delete` above (DELETE /records/<id>/), then only
  // read and decided here. The queue has no create or update route (IR-496).
  listDeleteRequests:      (params?: Record<string, unknown>, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<PaginatedResponse<DeleteRequest>>("/records/delete-requests/", {
      params,
      signal: options.signal,
    }),
  /** How many requests are in each state, for the count beside each tab (IR-1138). */
  deleteRequestCounts:     () =>
    apiClient.get<DeleteRequestCounts>("/records/delete-requests/counts/"),
  approveDeleteRequest:    (id: number) =>
    apiClient.post(`/records/delete-requests/${id}/approve/`),
  declineDeleteRequest:    (id: number, note: string) =>
    apiClient.post(`/records/delete-requests/${id}/decline/`, { note }),
};
