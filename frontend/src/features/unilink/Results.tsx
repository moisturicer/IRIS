import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { Badge } from "@/components/ui/Badge";
import { FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import type { Gap, PaperFound, Submission } from "@/types/unilink";

import { MoreToConsider } from "./MoreToConsider";
import { Quote, QuotePair } from "./Quotes";
import { Teams } from "./Teams";
import { isFinished, typeLabel } from "./words";

/** What a search found, each part as soon as it is ready. */
export function Results({ submission }: { submission: Submission }) {
  const { gaps, offers, more, matches, papers, state } = submission;
  return (
    <>
      {gaps && <Gaps gaps={gaps} />}
      {matches && <Teams matches={matches} gaps={gaps ?? []} offers={offers ?? []} />}
      {papers && <Papers papers={papers} />}
      {more && more.length > 0 && <MoreToConsider items={more} />}
      {isFinished(state) && <p role="status" className="sr-only">The search has ended.</p>}
    </>
  );
}

/** One part of the results: a heading, a line on how to read it, and its list. */
export function Part({ id, title, intro, children }: { id: string; title: string; intro?: string; children: ReactNode }) {
  return (
    <section aria-labelledby={id} className="border-t border-divider pt-section-lg">
      <h2 id={id} className="font-display text-title font-semibold text-ink">{title}</h2>
      {intro && <p className="mt-1 text-body text-ink-quiet">{intro}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}

function Gaps({ gaps }: { gaps: Gap[] }) {
  if (gaps.length === 0) {
    return (
      <Part id="unilink-gaps" title="Questions about your project">
        <p className="text-body text-ink">No clear gaps found. If something is still open, say so in your text and send it again.</p>
      </Part>
    );
  }
  return (
    <Part id="unilink-gaps" title="Questions about your project"
      intro="AI wrote these from your text, and it can be wrong. Each shows the sentence that raised it.">
      <ol aria-labelledby="unilink-gaps" className="divide-y divide-divider">
        {gaps.map((gap) => (
          <li key={gap.id} className="space-y-2 py-4 first:pt-0 last:pb-0">
            <h3 className="break-words text-heading font-semibold text-ink">{gap.question}</h3>
            <p className="text-small text-ink-quiet">
              {[typeLabel(gap.type), gap.importance === "critical" ? "The plan depends on it" : "Would help"].filter(Boolean).join(" · ")}
            </p>
            {gap.plain && gap.plain !== gap.question && <p className="break-words text-body text-ink">{gap.plain}</p>}
            <Quote who="You wrote">{gap.quote}</Quote>
          </li>
        ))}
      </ol>
    </Part>
  );
}

function Papers({ papers }: { papers: PaperFound[] }) {
  return (
    <Part id="unilink-papers" title="Published papers">
      {papers.length === 0 ? (
        <p className="text-body text-ink">No paper in IRIS was close enough to show.</p>
      ) : (
        <ul aria-labelledby="unilink-papers" className="divide-y divide-divider">
          {papers.map(({ paper, ...found }) => (
            <li key={paper.id} className="space-y-3 py-4 first:pt-0 last:pb-0">
              <div>
                <h3 className="break-words text-heading font-semibold text-ink">
                  <Link to={`/records/${paper.id}`} className={cn("rounded-control hover:text-accent", FOCUS_RING)}>{paper.title}</Link>
                </h3>
                <p className="text-small text-ink-quiet">{[(paper.authors ?? []).join(", "), paper.year].filter(Boolean).join(" · ")}</p>
              </div>
              <p className="flex flex-wrap items-baseline gap-x-2 gap-y-1 text-body text-ink">
                <Badge>{found.label === "builds_on" ? "Could build on" : "Related"}</Badge>
                <span className="min-w-0 break-words">{found.reason}</span>
              </p>
              {(found.project_quote || found.paper_quote) && (
                <QuotePair yours={found.project_quote} theirs={found.paper_quote} theirLabel="The paper says" />
              )}
            </li>
          ))}
        </ul>
      )}
    </Part>
  );
}
