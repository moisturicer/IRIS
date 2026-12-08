/**
 * The System Admin's Research performance page (IR-1388).
 *
 * How each college and department is doing in research, ranked by papers
 * published, with a year filter. Counts only: no paper and no person is
 * named. A paper counts once for each of its owners' departments and once per
 * college, so department totals can add up to more than the papers counted;
 * the page says so before the table.
 *
 *   GET /records/performance/?year=
 */
import { Fragment, useId, useState } from "react";

import { performanceApi, type PerformanceCounts } from "@/api/performance";
import { PageHeader } from "@/components/layout/PageHeader";
import { InterruptedState } from "@/components/shared/InterruptedState";
import { LoadFailedAlert } from "@/components/shared/LoadFailedAlert";
import { Select } from "@/components/ui/Select";
import { Spinner } from "@/components/ui/Spinner";
import { useApiRead } from "@/hooks/useApiRead";
import { failureMessage } from "@/lib/readFailure";

const COLUMNS = ["Published", "In review", "Flagged for IP", "Flagged for commercialization", "Median days to publish"];

function Cells({ row, minMeasured }: { row: PerformanceCounts; minMeasured: number }) {
  return (
    <>
      <td className="px-3 py-2 text-right tabular-nums font-semibold">{row.published_papers}</td>
      <td className="px-3 py-2 text-right tabular-nums">{row.papers_in_review}</td>
      <td className="px-3 py-2 text-right tabular-nums">{row.ip_flagged}</td>
      <td className="px-3 py-2 text-right tabular-nums">{row.commercialization_flagged}</td>
      <td className="px-3 py-2 text-right tabular-nums">
        {row.median_days_to_publish != null ? (
          row.median_days_to_publish
        ) : (
          <span className="text-ink-quiet" title={`Shown from ${minMeasured} measured papers`}>
            Too few ({row.measured} of {minMeasured})
          </span>
        )}
      </td>
    </>
  );
}

export default function ResearchPerformancePage() {
  const ids = useId();
  const [year, setYear] = useState<number | null>(null);
  const read = useApiRead((signal) => performanceApi.get(year, { signal }).then((r) => r.data), [year]);
  const data = read.data;

  return (
    <div>
      <PageHeader
        title="Research performance"
        description="Papers by college and department, ranked by papers published. Counts only: no paper or person is named."
        actions={
          <Select
            id={`${ids}-year`}
            label="Year completed"
            inline
            size="sm"
            value={year == null ? "" : String(year)}
            onChange={(e) => setYear(e.target.value ? Number(e.target.value) : null)}
          >
            <option value="">All years</option>
            {(data?.years ?? (year != null ? [year] : [])).map((y) => <option key={y} value={y}>{y}</option>)}
          </Select>
        }
      />

      <div className="mb-section space-y-1 text-small text-ink-quiet">
        <p>
          A paper counts once for each department its owners belong to, and once per college, so department
          totals can add up to more than the number of papers. Drafts are never counted.
        </p>
        <p>
          Median days to publish runs from a paper's submission to its publication. It covers only papers
          submitted through IRIS since the workflow log began, and shows once a row has enough of them.
        </p>
      </div>

      {read.status === "interrupted" && <InterruptedState what="research performance" onRetry={read.retry} />}
      {read.status === "loading" && (
        <div className="flex justify-center py-16">
          <Spinner size="lg" label="Loading research performance" onRetry={read.retry} />
        </div>
      )}
      {read.status === "failed" && (
        <LoadFailedAlert
          message={failureMessage(read.error, { lead: "Research performance didn't load." })}
          onRetry={read.retry}
        />
      )}
      {read.status === "ready" && data && (
        data.colleges.length === 0 && !data.no_department ? (
          <p className="text-body text-ink-quiet">No papers to count{data.year != null ? ` for ${data.year}` : ""}.</p>
        ) : (
          <>
            <p className="mb-2 text-small text-ink-quiet">
              {data.papers} {data.papers === 1 ? "paper" : "papers"} counted{data.year != null ? `, completed in ${data.year}` : ""}.
            </p>
            <div className="overflow-x-auto rounded-card border border-divider bg-surface">
              <table className="w-full text-body text-ink">
                <caption className="sr-only">Research performance by college and department</caption>
                <thead className="bg-selected text-small text-ink-quiet">
                  <tr>
                    <th scope="col" className="px-3 py-2 text-left font-semibold">College and department</th>
                    {COLUMNS.map((c) => <th key={c} scope="col" className="px-3 py-2 text-right font-semibold">{c}</th>)}
                  </tr>
                </thead>
                <tbody className="divide-y divide-divider">
                  {data.colleges.map((college) => (
                    <Fragment key={college.id}>
                      <tr className="bg-surface">
                        <th scope="row" className="px-3 py-2 text-left font-semibold">{college.name}</th>
                        <Cells row={college} minMeasured={data.min_measured} />
                      </tr>
                      {college.departments.map((department) => (
                        <tr key={department.id}>
                          <th scope="row" className="py-2 pl-8 pr-3 text-left font-normal">{department.name}</th>
                          <Cells row={department} minMeasured={data.min_measured} />
                        </tr>
                      ))}
                    </Fragment>
                  ))}
                  {data.no_department && (
                    <tr>
                      <th scope="row" className="px-3 py-2 text-left font-semibold italic">{data.no_department.name}</th>
                      <Cells row={data.no_department} minMeasured={data.min_measured} />
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </>
        )
      )}
    </div>
  );
}
