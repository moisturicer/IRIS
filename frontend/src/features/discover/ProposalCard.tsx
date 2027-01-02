import { useState, type ReactNode } from "react";

import { ResearchCard } from "@/components/shared/ResearchCard";
import { Modal } from "@/components/ui/Modal";
import { cn } from "@/lib/utils";
import type { ProposalSummary } from "@/types/records";

const authorsOf = (proposal: ProposalSummary) => (proposal.authors ?? []).join(", ");

/** The server's words that this isn't approved research (ADR-032 §8). */
export function ProposalStatusLabel({ proposal, quiet = false }: { proposal: ProposalSummary; /** Where something else on the card matters more. */ quiet?: boolean }) {
  return (
    <span className={cn("inline-flex items-start gap-1.5 text-small", quiet ? "text-ink-quiet" : "font-semibold text-ink")}>
      <i className="fas fa-hourglass-half mt-1 text-label text-ink-quiet" aria-hidden />
      <span className="min-w-0 break-words">{proposal.status_label}</span>
    </span>
  );
}

interface ProposalCardProps {
  proposal: ProposalSummary;
  headingLevel?: 2 | 3;
  /** Marks the words searched for. */
  highlight?: (text: string) => ReactNode;
}

/**
 * An open Proposal, as anyone but its participants sees it (ADR-032 §8): title,
 * abstract, Area, authors and status, and nothing else. It has no page they may
 * open, so its title opens the same facts with the whole abstract.
 */
export function ProposalCard({ proposal, headingLevel, highlight = (text) => text }: ProposalCardProps) {
  const [open, setOpen] = useState(false);
  const authors = authorsOf(proposal);
  return (
    <>
      <ResearchCard
        compact
        headingLevel={headingLevel}
        onOpen={() => setOpen(true)}
        title={proposal.title}
        titleContent={highlight(proposal.title)}
        eyebrow={proposal.classification_name && <span className="text-accent">{proposal.classification_name}</span>}
        byline={authors ? highlight(authors) : undefined}
        summary={proposal.abstract ? highlight(proposal.abstract) : undefined}
        status={<ProposalStatusLabel proposal={proposal} />}
      />
      <ProposalDialog proposal={open ? proposal : null} onClose={() => setOpen(false)} />
    </>
  );
}

/** One Proposal's card, opened. */
export function ProposalDialog({ proposal, onClose }: { proposal: ProposalSummary | null; onClose: () => void }) {
  if (!proposal) return null;
  const facts = [authorsOf(proposal), proposal.classification_name].filter(Boolean).join(" · ");
  return (
    <Modal open onClose={onClose} title={proposal.title} displayTitle size="lg">
      <div className="space-y-4">
        <div className="space-y-1">
          {facts && <p className="break-words text-body text-ink-quiet">{facts}</p>}
          <ProposalStatusLabel proposal={proposal} />
        </div>
        <p className="text-justified whitespace-pre-line break-words text-body text-ink">
          {proposal.abstract || "This proposal has no abstract."}
        </p>
      </div>
    </Modal>
  );
}
