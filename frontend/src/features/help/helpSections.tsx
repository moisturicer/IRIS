import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { guidelinesHref } from "@/features/guidelines/sectionId";
import { GuidedToursHelp } from "@/features/onboarding/GuidedToursHelp";
import { toursFor } from "@/features/onboarding/tourPages";

import { canAccess, hasReviewWork } from "@/lib/access";
import type { RoleName } from "@/lib/constants";
import type { ReviewAccess } from "@/types/auth";

/** Who is reading Help: enough to know which screens they can open. */
export interface HelpReader {
  role:          RoleName | null | undefined;
  reviewAccess?: ReviewAccess | null;
  /** `can_author` from `/users/me/` (IR-1096): Publishing help follows it. */
  canAuthor?:    boolean;
}

export interface HelpSection {
  /** The anchor: `/settings?tab=help#<id>` (`/help#<id>` redirects there). Stable, because other screens link to it. */
  id:    string;
  title: string;
  /**
   * Whether this reader sees the section. Each one asks the same question the
   * sidebar and route guards ask (`lib/access.ts`), so Help never explains a
   * screen the reader cannot open. Absent means everyone.
   */
  shownTo?: (reader: HelpReader) => boolean;
  body: ReactNode;
}

const reviews = (r: HelpReader) => canAccess(r.role, "reviewQueue") && hasReviewWork(r.reviewAccess);

/**
 * Help's content (IR-745), in reading order.
 *
 * Written in the project's vocabulary (CONTEXT.md) and describing only what
 * is built: PRODUCT.md's honest-copy rule applies to Help as much as to any
 * screen. When a feature changes, its section here changes with it.
 */
export const HELP_SECTIONS: HelpSection[] = [
  {
    // Tours are taken again only from here (IR-1342, AC 5), each reader's own
    // (IR-1392); a role with no tour built yet has no section.
    id: "guided-tours",
    title: "Guided tours",
    shownTo: (r) => toursFor(r).length > 0,
    body: <GuidedToursHelp />,
  },
  {
    id: "discover",
    title: "Finding research",
    body: (
      <>
        <p>
          Discover is the catalogue of published research. Search it, and narrow the results by
          record type, year, or whether a record has IP.
        </p>
        <p>
          Open a result to read it. A record has an <strong>Overview</strong>, with its abstract and
          an AI Overview that IRIS derived from the paper, and a <strong>Paper</strong> section with
          the manuscript itself. The abstract is what the authors wrote; the AI Overview is not, and
          it cites the pages it draws on.
        </p>
        <p>
          From a record you can <strong>Save</strong> it to your Library, <strong>Share</strong> its
          link, cite it, or use Ask IRIS to ask questions about that one paper.
        </p>
      </>
    ),
  },
  {
    id: "downloads",
    title: "Downloading a paper",
    body: (
      <>
        <p>
          Every reader who can see a published paper can read it inside IRIS. Saving a copy to take
          away is a download, and needs RDCO's approval: choose <strong>Request download</strong>{" "}
          and say why you need it.
        </p>
        <p>
          If RDCO approves, you can download that paper while signed in until the grant expires. A
          declined or expired request can be made again. A paper's owners, its Adviser, office
          staff and its assigned reviewers download without asking.
        </p>
      </>
    ),
  },
  {
    id: "ask-iris",
    title: "Asking IRIS",
    shownTo: (r) => canAccess(r.role, "ai"),
    body: (
      <>
        <p>
          Ask IRIS answers questions from the research you are allowed to read. Each answer cites
          the passages it is based on, with the page they come from; open a citation to go to that
          page of the paper and check it.
        </p>
        <p>
          Your conversations are saved, and only you can see them. Reopen one from the conversation
          list to carry on where you left off.
        </p>
        <p>
          When IRIS cannot write an answer, it says so and still shows the sources it found, rather
          than guessing.
        </p>
      </>
    ),
  },
  {
    id: "library",
    title: "Your Library",
    shownTo: (r) => canAccess(r.role, "library"),
    body: (
      <>
        <p>
          My Library holds the records you have saved, on every device you sign in on. Nobody else
          can see it. Give a saved record a reading status (Want to read, Reading or Completed), and
          group saved records into folders of your own, which follow your account too.
        </p>
        <p>
          Your own research is listed there too. Reading history, the papers you opened recently,
          stays in this browser and is cleared when you sign out.
        </p>
      </>
    ),
  },
  {
    id: "calls",
    title: "Calls & Conferences",
    shownTo: (r) => canAccess(r.role, "opportunities"),
    body: (
      <p>
        Calls for papers from conferences, congresses, symposia, workshops, journals and book chapters,
        soonest paper deadline first. Each call says whether it is accepting papers, and when its event is
        happening. Filter by type or Area, and save the ones you want to keep: saved calls follow your
        account and stay in My Library, under Saved calls, until you remove them. RDCO posts calls, and
        an Adviser's call appears once RDCO confirms it.
      </p>
    ),
  },
  {
    id: "publishing",
    title: "Publishing your research",
    shownTo: (r) => r.canAuthor === true,
    body: (
      <>
        <p>
          Choose <strong>Publish</strong> on Discover to start a record. Pick its type (Proposal,
          Thesis / Research or Project), fill in its details, name your Adviser and upload the
          manuscript. Your Adviser cannot also be one of the record&rsquo;s owners.
        </p>
        <p>
          What each type needs, and the Templates to follow, are on{" "}
          <Link to={guidelinesHref()} className="font-medium text-accent underline underline-offset-2">Guidelines</Link>,
          including the proposal formats Advisers share. Only the manuscript is needed to submit.
        </p>
        <p>
          Every paper starts under an embargo. An embargo keeps a paper&rsquo;s text from going to
          outside AI companies, so Ask IRIS won&rsquo;t use it, and it can&rsquo;t be published. It
          doesn&rsquo;t hide the paper from people who can read it in IRIS.
          Only your Adviser or RDCO can release it, or give it a date to review it by. That date
          doesn&rsquo;t end the embargo. If your paper may be covered by an agreement or a patent,
          tell your Adviser.
          Text already sent can&rsquo;t be recalled.
        </p>
        <p>
          Each paper keeps the answer its Contact person gave to &ldquo;may AI use my
          papers?&rdquo; when its draft was created. When that answer is Yes and the embargo is
          released, the text is sent as soon as you upload the manuscript, or as soon as the
          release happens, not when you submit. Publish doesn&rsquo;t ask for consent.
        </p>
        <p>
          Once submitted, the record goes to your Adviser first. If anyone reviewing it asks for a
          revision, the record waits on you: make the changes and <strong>submit a new
          version</strong>. An accepted Proposal can be continued as a Thesis or Project.
        </p>
      </>
    ),
  },
  {
    id: "review-workflow",
    title: "How a record moves through review",
    body: (
      <>
        <p>
          Every record is reviewed by its Adviser first. A Proposal ends there: the Adviser accepts
          or rejects it, and an accepted Proposal is not published.
        </p>
        <p>
          For a Thesis / Research or Project, the Adviser can request a revision, reject it, or
          accept it and send it on: to the offices that need to review it, or straight to RDCO.
          ITSO reviews intellectual property and patents, IERC ethics compliance and KTTO
          commercial potential. The offices review at the same time, each settling its own
          clearance, and RDCO can ask an office too. RDCO reviews last: the paper reaches RDCO
          once every office has cleared it. Only RDCO can publish a paper or keep it unlisted, and
          RDCO decides, or rejects the paper, only once every office has cleared it.
        </p>
        <p>
          Any reviewer may ask the owners for a revision. The owners answer with a new version, and
          only the offices that need to look again do so; clearances already given stand. A rejected
          record is archived and cannot be resubmitted: start a new record instead.
        </p>
      </>
    ),
  },
  {
    id: "reviewing",
    title: "Reviewing records",
    shownTo: reviews,
    body: (
      <>
        <p>
          My Reviews is your own review work: <strong>To review</strong>, <strong>In review</strong>{" "}
          and <strong>Done</strong>. It includes records your office holds that nobody has claimed
          yet; claim one to review it.
        </p>
        <p>
          Finish your review with <strong>Finish review</strong>. Choose <strong>Clear</strong> when
          nothing in your office&rsquo;s area holds the record back, or <strong>Request changes</strong>{" "}
          when something must change first, saying what. A specialist office never rejects a record.
          After a request for changes your review stays open: the record waits on its owners, and
          once they send a new version your office reviews it again. RDCO decides only once every
          office has cleared.
        </p>
      </>
    ),
  },
  {
    id: "office-console",
    title: "Coordinating your office",
    shownTo: (r) => reviews(r) && r.reviewAccess?.is_coordinator === true,
    body: (
      <p>
        As your office&rsquo;s coordinator you see every review in your office, not only your own,
        and you assign its records to reviewers. Open the office console from My Reviews. You may
        also extend a due date, with a reason that stays visible beside the original date.
      </p>
    ),
  },
  {
    id: "analytics",
    title: "Workflow analytics",
    shownTo: (r) => canAccess(r.role, "reviewAnalytics"),
    body: (
      <p>
        Workflow analytics shows how review is going in every office: how long papers wait at each
        stage, and what is overdue. Open it from the RDCO section of the sidebar.
      </p>
    ),
  },
  {
    id: "rdco",
    title: "RDCO",
    shownTo: (r) => canAccess(r.role, "users"),
    body: (
      <>
        <p>The RDCO part of the sidebar holds the research office&rsquo;s coordination tools:</p>
        <ul>
          <li><strong>Users</strong>: give Student or Adviser roles and lock or unlock accounts. Office roles and coordinator assignments belong to the System Admin.</li>
          <li><strong>Role Requests</strong>: approve or decline the Student or Adviser role someone requested at registration.</li>
          <li><strong>Download Requests</strong> and <strong>Delete Requests</strong>: decide requests to download or delete a paper.</li>
          <li><strong>Import Records</strong>: file research on someone&rsquo;s behalf.</li>
        </ul>
        <p>The System Admin alone reads the Audit Log. RDCO cannot change a System Admin account.</p>
      </>
    ),
  },
  {
    id: "administration",
    title: "Administration",
    shownTo: (r) => canAccess(r.role, "adminUsers"),
    body: (
      <>
        <p>The Administration part of the sidebar belongs to the System Admin:</p>
        <ul>
          <li><strong>Users</strong>: give office roles (RDCO, ITSO, IERC and KTTO) and name office coordinators. RDCO approves Student and Adviser roles and handles role requests.</li>
          <li><strong>Audit Log</strong>: read and export the record of workflow acts.</li>
        </ul>
        <p>The System Admin has no review or clearance duties. RDCO handles research coordination, paper download requests and paper deletion requests.</p>
      </>
    ),
  },
  {
    id: "account",
    title: "Your account",
    shownTo: (r) => canAccess(r.role, "settings"),
    body: (
      <>
        <p>
          The menu under your name has two pages. <strong>Profile</strong> is what other people signed in to
          IRIS see of you. <strong>Settings</strong> is where you change it, in its <strong>Profile</strong> section
          (your photo, name, bio and research interests), and where your account and security, data privacy and
          consent, and your role are.
        </p>
        <p>
          Notifications arrive under the bell at the top of the sidebar; <strong>View all
          notifications</strong> opens the full list. Forgot your password? Use <strong>Forgot password?</strong> on the
          sign-in screen.
        </p>
      </>
    ),
  },
  {
    id: "still-stuck",
    title: "Still stuck?",
    body: (
      <p>
        Contact the Research and Development Coordinating Office (RDCO). If something went wrong on
        a page, its error screen has details you can copy and send them.
      </p>
    ),
  },
];

/** The sections this reader sees, in order. */
export function sectionsFor(reader: HelpReader): HelpSection[] {
  return HELP_SECTIONS.filter((s) => !s.shownTo || s.shownTo(reader));
}
