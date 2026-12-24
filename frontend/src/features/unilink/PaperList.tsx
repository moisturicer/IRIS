import { Link } from "react-router-dom";

import { Badge } from "@/components/ui/Badge";
import { FOCUS_RING } from "@/components/ui/interaction";
import { cn } from "@/lib/utils";
import type { PaperFound } from "@/types/unilink";

import { QuotePair } from "./Quotes";

interface PaperListProps {
  papers: PaperFound[];
  /** The id of the heading above it. */
  labelledBy: string;
  /** Who wrote the project's sentence, when it isn't the reader. */
  projectLabel?: string;
}

/** Published papers UniLink found, each with why and both sentences. Never "continues": that is a real link (ADR-082 §11). */
export function PaperList({ papers, labelledBy, projectLabel }: PaperListProps) {
  return (
    <ul aria-labelledby={labelledBy} className="divide-y divide-divider">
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
            <QuotePair yours={found.project_quote} yourLabel={projectLabel} theirs={found.paper_quote} theirLabel="The paper says" />
          )}
        </li>
      ))}
    </ul>
  );
}
