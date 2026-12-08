/**
 * Research performance by college and department (IR-1388): the System Admin
 * alone, counts only.
 *
 *   GET /records/performance/?year=   year optional; "All years" sends none
 */
import { apiClient } from "./client";

/** One row's counts: a college, a department, or "No department on file". */
export interface PerformanceCounts {
  name: string;
  papers: number;
  published_papers: number;
  papers_in_review: number;
  ip_flagged: number;
  commercialization_flagged: number;
  /** Null below `min_measured` measured papers. */
  median_days_to_publish: number | null;
  /** Published papers whose submission and publication are both in the log. */
  measured: number;
}

export interface CollegePerformance extends PerformanceCounts {
  id: number;
  departments: (PerformanceCounts & { id: number })[];
}

export interface ResearchPerformance {
  year: number | null;
  /** Completion years present, newest first. */
  years: number[];
  /** Distinct papers counted. */
  papers: number;
  /** Ranked by published papers. */
  colleges: CollegePerformance[];
  no_department: PerformanceCounts | null;
  min_measured: number;
}

export const performanceApi = {
  get: (year: number | null, options: { signal?: AbortSignal } = {}) =>
    apiClient.get<ResearchPerformance>("/records/performance/", {
      params: year == null ? {} : { year },
      signal: options.signal,
    }),
};
