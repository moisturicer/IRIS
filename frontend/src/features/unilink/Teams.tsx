import { useId, useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import type { Gap, Match, MatchPair, Offer } from "@/types/unilink";

import { QuotePair } from "./Quotes";
import { Part } from "./Results";

const offers = (pair: MatchPair) => pair.direction === "they_offer";

interface TeamsProps { matches: Match[]; gaps: Gap[]; offers: Offer[] }

/**
 * The teams found. Nothing here says what another team lacks: only their own
 * sentence is shown, beside the reader's (ADR-082 decision 8).
 */
export function Teams({ matches, gaps, offers: yours }: TeamsProps) {
  const known = matches.filter((match) => match.proposal && Array.isArray(match.pairs));
  const have = known.filter((match) => match.pairs.some(offers));
  const want = known.filter((match) => !match.pairs.some(offers));

  if (known.length === 0) {
    return (
      <Part id="unilink-teams" title="No match yet">
        <p className="text-body text-ink">
          No open proposal fits right now. New ones open over time, so send this again later.{gaps.length > 0 && " The questions above still hold."}
        </p>
      </Part>
    );
  }
  return (
    <>
      {have.length > 0 && (
        <Part id="unilink-have" title="Teams that may have what you need">
          <TeamList matches={have} gaps={gaps} offers={yours} labelledBy="unilink-have" />
        </Part>
      )}
      {want.length > 0 && (
        <Part id="unilink-want" title="Teams that may want what you have">
          <TeamList matches={want} gaps={gaps} offers={yours} labelledBy="unilink-want" />
        </Part>
      )}
    </>
  );
}

function TeamList({ matches, gaps, offers: yours, labelledBy }: TeamsProps & { labelledBy: string }) {
  return (
    <ul aria-labelledby={labelledBy} className="divide-y divide-divider">
      {matches.map(({ proposal, pairs, other_field }) => {
        const have = pairs.filter(offers);
        const want = pairs.filter((pair) => !offers(pair));
        return (
          <li key={proposal.id} className="space-y-4 py-6 first:pt-0 last:pb-0">
            <div>
              <h3 className="break-words text-heading font-semibold text-ink">{proposal.title}</h3>
              <p className="text-small text-ink-quiet">
                {[(proposal.authors ?? []).join(", "), proposal.classification_name].filter(Boolean).join(" · ")}
              </p>
              {other_field && <Badge className="mt-2">From another field</Badge>}
            </div>
            {have.map((pair) => (
              <div key={`have-${pair.item}`} className="space-y-2">
                <Topic label="Your question">{gaps.find((gap) => gap.id === pair.item)?.question}</Topic>
                <QuotePair yours={pair.your_quote} theirs={pair.their_quote} theirLabel="They wrote" />
                {pair.reason && (
                  <p className="break-words text-body text-ink">
                    <strong className="font-semibold">{pair.verdict === "full" ? "Why it may fit:" : "Why it may fit in part:"}</strong> {pair.reason}
                  </p>
                )}
                {pair.concern && (
                  <p className="break-words text-body text-ink"><strong className="font-semibold">Check first:</strong> {pair.concern}</p>
                )}
              </div>
            ))}
            {have.length > 0 && want.length > 0 && <h4 className="text-body font-semibold text-ink">They may also want what you have</h4>}
            {want.map((pair) => (
              <div key={`want-${pair.item}`} className="space-y-2">
                <Topic label="You have">{yours.find((offer) => offer.id === pair.item)?.text}</Topic>
                <QuotePair yours={pair.your_quote} theirs={pair.their_quote} theirLabel="They wrote" />
              </div>
            ))}
            {proposal.abstract && <Abstract title={proposal.title} text={proposal.abstract} />}
          </li>
        );
      })}
    </ul>
  );
}

function Abstract({ title, text }: { title: string; text: string }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <div>
      <Button type="button" variant="outline" size="sm" aria-expanded={open} aria-controls={open ? id : undefined}
        aria-label={`Abstract of ${title}`} onClick={() => setOpen(!open)}>
        Abstract
        <i className={`fas ${open ? "fa-chevron-up" : "fa-chevron-down"} text-2xs`} aria-hidden />
      </Button>
      {open && <p id={id} className="text-justified mt-2 whitespace-pre-line break-words text-body text-ink">{text}</p>}
    </div>
  );
}

function Topic({ label, children }: { label: string; children?: string }) {
  if (!children) return null;
  return <p className="break-words text-body text-ink"><span className="text-ink-quiet">{label}:</span> {children}</p>;
}
