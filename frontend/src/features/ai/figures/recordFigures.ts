import { createContext, useEffect, useState } from "react";
import { recordsApi } from "@/api/records";
import type { FiguresByRecord, PaperFigure } from "./placeFigures";

/** The figures of the papers the answers below cite. Empty outside a provider, so nothing is drawn. */
export const RecordFiguresContext = createContext<FiguresByRecord>({});

/**
 * Each paper's captioned figures, asked for once (IR-293). Django decides who
 * may read them; a refusal or a failure is a paper with no figures, so the
 * answer reads as it did.
 */
export function useRecordFigures(recordIds: readonly number[]): FiguresByRecord {
  const [figures, setFigures] = useState<Record<number, readonly PaperFigure[]>>({});
  const missing = [...new Set(recordIds)].filter((id) => !(id in figures)).sort((a, b) => a - b).join(",");
  useEffect(() => {
    if (!missing) return;
    let current = true;
    void Promise.all(missing.split(",").map(Number).map((id) =>
      recordsApi.figures(id).then(({ data }) => [id, Array.isArray(data) ? data : []] as const, () => [id, []] as const),
    )).then((found) => {
      if (current) setFigures((known) => ({ ...known, ...Object.fromEntries(found) }));
    });
    return () => { current = false; };
  }, [missing]);
  return figures;
}
