import { useEffect, useId, useRef, type ReactNode } from "react";
import { Link } from "react-router-dom";

import { ResearchCard } from "@/components/shared/ResearchCard";
import { Spinner } from "@/components/ui/Spinner";
import { FOCUS_RING, COLOUR_TRANSITION } from "@/components/ui/interaction";
import { PILL_SECONDARY } from "@/components/ui/pillStyles";
import { PaperThumbnail } from "@/features/discover/PaperThumbnail";
import { INSTITUTION } from "@/config/institution";
import { personPath } from "@/lib/access";
import { cn } from "@/lib/utils";
import type { Collaborator, ProfilePaper, PublicProfile } from "@/types/people";

import { PersonAvatar } from "./PersonAvatar";
import { affiliationOf, displayName, initialsOf } from "./names";
import type { ListKey, ListState, PersonProfileModel } from "./usePersonProfile";

/**
 * Fits both `PublicProfile` and the signed-in user (IR-948). `role_label` is a string because an account
 * with no role has none.
 */
export type ProfileSubject = Omit<PublicProfile, "id" | "role_label"> & { role_label: string };

export type ProfileLists = Omit<PersonProfileModel, "profile"> & { onMore: (key: ListKey) => void };

interface PersonProfileViewProps {
  profile: ProfileSubject;
  /** Omitted, the page shows no paper lists and claims nothing about them. */
  lists?: ProfileLists;
  /** Your own Profile: its empty state says "You have", not "<Name> has". */
  self?: boolean;
}

/**
 * A Profile (IR-700), one design for everyone including yourself (IR-948). Presentation only. Empty fields
 * are left out. Counts are what the reader may read (IR-1133); no summed views or citations.
 */
export function PersonProfileView({ profile, lists, self = false }: PersonProfileViewProps) {
  const name = displayName(profile);
  const roleAndUnit = [profile.role_label, affiliationOf(profile)].filter(Boolean).join(" · ");
  const interests = profile.research_interests;
  // A failed list is not an empty one: it keeps its place and says so.
  const showsRail = lists !== undefined
    && (lists.collaborators.items.length > 0 || lists.collaborators.error !== null || lists.collaborators.loading);

  return (
    <div className="[container-type:inline-size] [container-name:profile]">
      <div className="max-w-4xl">
        <header className="flex flex-wrap items-start gap-6">
          <PersonAvatar photoUrl={profile.photo_url} initials={initialsOf(profile)} alt={name} size="lg" />
          <div className="min-w-0 flex-1 basis-48">
            <h1 className="font-display text-title font-semibold text-ink sm:text-display">{name}</h1>
            {roleAndUnit && <p className="mt-1 text-body text-ink-quiet">{roleAndUnit}</p>}
            <p className="text-small text-ink-quiet">{INSTITUTION.name}</p>
          </div>
        </header>

        <div
          className={cn(
            "mt-8 border-t border-divider pt-8",
            showsRail && "grid gap-y-8 [@container_profile_(min-width:48rem)]:grid-cols-[minmax(0,1fr)_16rem] [@container_profile_(min-width:48rem)]:gap-x-10",
          )}
        >
          <div className="min-w-0 divide-y divide-divider">
            {profile.bio && (
              <Section title="About">
                <p className="whitespace-pre-line break-words text-body text-ink-quiet">{profile.bio}</p>
              </Section>
            )}

            {interests.length > 0 && (
              <Section title="Research interests">
                <ul aria-label="Research interests" className="flex flex-wrap gap-1.5">
                  {interests.map((tag) => (
                    <li key={tag} className="rounded-full px-3 py-0.5 text-small font-semibold text-ink ring-1 ring-field">
                      {tag}
                    </li>
                  ))}
                </ul>
              </Section>
            )}

            {lists && (
              <>
                <PaperSection
                  title="Papers"
                  list={lists.research}
                  onMore={() => lists.onMore("research")}
                  empty={self ? "You have no published papers yet" : `${profile.first_name} has no published papers yet`}
                />
                <PaperSection title="Advised" list={lists.advised} onMore={() => lists.onMore("advised")} />
              </>
            )}
          </div>

          {lists && showsRail && (
            <CollaboratorRail list={lists.collaborators} onMore={() => lists.onMore("collaborators")} />
          )}
        </div>
      </div>
    </div>
  );
}

function Section({ title, count, children }: { title: string; count?: number | null; children: ReactNode }) {
  const id = useId();
  return (
    <section aria-labelledby={id} className="py-6 first:pt-0 last:pb-0">
      <h2 id={id} className="font-display text-title font-semibold text-ink">
        {title}
        {count != null && <>{" "}<span className="ml-1 text-body font-medium text-ink-quiet">{count}</span></>}
      </h2>
      <div className="mt-3">{children}</div>
    </section>
  );
}

/** After Show more, focus the first new row, not a button that has gone. */
function useFocusFirstNewRow(count: number) {
  const list = useRef<HTMLUListElement>(null);
  const focusAt = useRef<number | null>(null);
  useEffect(() => {
    if (focusAt.current === null || count <= focusAt.current) return;
    list.current?.querySelectorAll(":scope > li")[focusAt.current]?.querySelector<HTMLElement>("a")?.focus();
    focusAt.current = null;
  }, [count]);
  return { list, mark: () => { focusAt.current = count; } };
}

function ListFooter({ list, label, onMore }: { list: ListState<unknown>; label: string; onMore: () => void }) {
  if (list.loading || list.loadingMore) {
    return (
      <p role="status" className="mt-4 inline-flex items-center gap-2 text-small text-ink-quiet">
        <Spinner size="sm" /> Loading…
      </p>
    );
  }
  if (list.error) {
    return (
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <p role="alert" className="text-small text-ink-quiet">{list.error}</p>
        <button type="button" onClick={onMore} className={cn(PILL_SECONDARY, FOCUS_RING)}>Try again</button>
      </div>
    );
  }
  if (!list.hasMore) return null;
  return (
    <button
      type="button"
      onClick={onMore}
      aria-label={`Show more ${label}`}
      className={cn(PILL_SECONDARY, FOCUS_RING, "mt-4")}
    >
      Show more
    </button>
  );
}

function PaperSection({ title, list, onMore, empty }: {
  title: string; list: ListState<ProfilePaper>; onMore: () => void;
  /** Omitted, the section is hidden instead. */
  empty?: string;
}) {
  const { list: rows, mark } = useFocusFirstNewRow(list.items.length);
  const none = list.items.length === 0 && !list.error && !list.loading && !list.loadingMore;
  if (none && !empty) return null;
  // A loading or failed list, or one with more and no server count, has no honest number.
  const shownCount = list.loading || list.error ? null : none ? 0 : list.count ?? (list.hasMore ? null : list.items.length);
  return (
    <Section title={title} count={shownCount}>
      {none && <p className="text-body text-ink-quiet">{empty}</p>}
      {list.items.length > 0 && (
        <ul ref={rows} aria-label={title} className="space-y-3">
          {list.items.map((paper) => (
            <li key={paper.id}>
              <ResearchCard
                layout="list"
                compact
                thumbnail={<PaperThumbnail recordId={paper.id} available={paper.has_manuscript} />}
                headingLevel={3}
                href={`/records/${paper.id}`}
                title={paper.title}
                eyebrow={[paper.classification_name, paper.record_type_name].filter(Boolean).join(" · ")}
                meta={paper.publication_year ? `Published ${paper.publication_year}` : undefined}
                byline={paper.authors.join(", ")}
                footer={
                  <span className="inline-flex items-center gap-1.5 text-ink-quiet" title="Accounts that have opened this paper">
                    <i className="fas fa-eye text-label text-accent" aria-hidden />
                    {paper.views} {paper.views === 1 ? "view" : "views"}
                  </span>
                }
              />
            </li>
          ))}
        </ul>
      )}
      <ListFooter list={list} label={title === "Papers" ? "research papers" : `${title.toLowerCase()} papers`} onMore={() => { mark(); onMore(); }} />
    </Section>
  );
}

function CollaboratorRail({ list, onMore }: { list: ListState<Collaborator>; onMore: () => void }) {
  const id = useId();
  const { list: rows, mark } = useFocusFirstNewRow(list.items.length);
  return (
    <aside
      aria-labelledby={id}
      className="border-t border-divider pt-6 [@container_profile_(min-width:48rem)]:border-l [@container_profile_(min-width:48rem)]:border-t-0 [@container_profile_(min-width:48rem)]:pl-8 [@container_profile_(min-width:48rem)]:pt-0"
    >
      <h2 id={id} className="font-display text-title font-semibold text-ink">Collaborators</h2>
      {list.items.length > 0 && (
        <ul ref={rows} className="-mx-2 mt-3">
          {list.items.map((person) => (
            <li
              key={person.id}
              className={cn(
                "relative flex min-h-11 items-center gap-3 rounded-control px-2 py-1.5 hover:bg-selected focus-within:bg-selected",
                COLOUR_TRANSITION,
              )}
            >
              <PersonAvatar photoUrl={person.photo_url} initials={initialsOf(person)} size="sm" />
              <div className="min-w-0">
                <Link
                  to={personPath(person.id)}
                  className={cn(
                    "block break-words rounded-control text-body font-semibold text-ink hover:text-accent",
                    COLOUR_TRANSITION,
                    FOCUS_RING,
                    "after:absolute after:inset-0 after:content-['']",
                  )}
                >
                  {displayName(person)}
                </Link>
                <p className="text-small text-ink-quiet">
                  {person.shared_papers} shared {person.shared_papers === 1 ? "paper" : "papers"}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
      <ListFooter list={list} label="collaborators" onMore={() => { mark(); onMore(); }} />
    </aside>
  );
}
