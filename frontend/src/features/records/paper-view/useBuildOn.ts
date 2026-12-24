import { useEffect } from "react";

import { recordsApi } from "@/api/records";
import { useApiRead } from "@/hooks/useApiRead";
import { useUniLinkStore } from "@/store/unilink.store";
import type { ProposalSummary, RecordDetail } from "@/types/records";
import type { PaperFound } from "@/types/unilink";

import { isReaderFacing } from "./readerFacing";

interface BuildOnAnswer {
  /** On an open Proposal: published papers it could build on. */
  papers: PaperFound[];
  /** On a published paper: open Proposals that could build on it. */
  proposals: ProposalSummary[];
}

export type BuildOnState =
  /** UniLink is off, or this record is neither: nothing is asked and nothing is shown. */
  | { kind: "none" }
  /** Whether UniLink is on isn't known yet. */
  | { kind: "checking" }
  | { kind: "loading" }
  | { kind: "failed"; retry: () => void }
  | ({ kind: "ready" } & BuildOnAnswer);

/** Whether a Proposal may be open to others (ADR-032 §8). Only its owners are told; for anyone else the server answers. */
const mayBeOpen = (record: RecordDetail) =>
  record.record_type_name === "Proposal" && record.proposal_visibility !== "private" && record.pipeline_status === "in_review";

const list = <T,>(value: T[] | undefined): T[] => (Array.isArray(value) ? value : []);

/** What UniLink links this record to, one read shared by the page's sections (IR-1459). */
export function useBuildOn(record: RecordDetail): BuildOnState {
  const availability = useUniLinkStore((state) => state.availability);
  const check = useUniLinkStore((state) => state.check);
  const applies = mayBeOpen(record) || isReaderFacing(record);
  const wanted = applies && availability === "on";

  useEffect(() => {
    if (applies && availability === "unknown") void check();
  }, [applies, availability, check]);

  const read = useApiRead<BuildOnAnswer | null>(async () => {
    if (!wanted) return null;
    try {
      const { data } = await recordsApi.buildOn(record.id);
      return {
        papers: list(data.papers).filter((found) => found?.paper).slice(0, 3),
        // An entry with no Proposal card is someone's private idea: never shown.
        proposals: list(data.proposals).flatMap((found) => (found?.proposal ? [found.proposal] : [])),
      };
    } catch (error) {
      // UniLink was switched off since it was last asked.
      if ((error as { response?: { status?: number } } | null)?.response?.status === 404) return null;
      throw error;
    }
  }, [record.id, wanted]);

  if (applies && (availability === "unknown" || availability === "checking")) return { kind: "checking" };
  if (!wanted) return { kind: "none" };
  if (read.status === "loading") return { kind: "loading" };
  if (read.status !== "ready") return { kind: "failed", retry: read.retry };
  return read.data ? { kind: "ready", ...read.data } : { kind: "none" };
}
