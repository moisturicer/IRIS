import type { RecordDetail } from "@/types/records";

/**
 * Whether Paper View shows what a reader of a published paper uses (IR-1401):
 * the AI Overview, Related works, Save, Cite and Share. Only a published paper
 * that is not a Proposal. A Proposal is never public, and a paper still in
 * review shows only what its review needs, as My Library's view of it does.
 */
export const isReaderFacing = (record: Pick<RecordDetail, "pipeline_status" | "record_type_name">) =>
  record.pipeline_status === "published" && record.record_type_name !== "Proposal";
