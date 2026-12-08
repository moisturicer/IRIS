/**
 * The reviewers' guided tours' steps (IR-1393): My Reviews and the Office
 * Console. Who is offered each is the tour table's (`tourPages.ts`).
 *
 * As with the student tours, each builder writes only what is on screen: the
 * page passes what it has (whose page it is, whether a paper is listed), and a
 * step whose target is not reachable drops out. Copy uses the words the page's
 * own controls use. Targets are DOM ids the pages put on their controls.
 */
import type { TourStep } from "@/components/tour/types";
import { TAKE_AGAIN } from "@/features/onboarding/tourPages";

export const REVIEWER_TOUR_TARGETS = {
  reviews: {
    tabs: "tour-reviews-tabs",
    list: "tour-reviews-list",
    sort: "tour-reviews-sort",
    whose: "tour-reviews-whose",
    console: "tour-reviews-console",
  },
  officeConsole: {
    workload: "tour-console-workload",
    reviews: "tour-console-reviews",
  },
} as const;

/** The last step built says where the tour is taken again. */
function endWithTakeAgain(steps: TourStep[]): TourStep[] {
  const last = steps[steps.length - 1];
  if (last) steps[steps.length - 1] = { ...last, body: `${last.body} ${TAKE_AGAIN}` };
  return steps;
}

export function myReviewsTourSteps({ office, coordinator, listed, filters }: {
  /** The reader's office, as the page shows it (ITSO); none for an Adviser. */
  office: string | null;
  /** The reader coordinates that office, so Mine / All of and the Office console are on screen. */
  coordinator: boolean;
  /** A paper is listed on the tab shown. */
  listed: boolean;
  /** The sort or filter row is on screen. */
  filters: boolean;
}): TourStep[] {
  const at = REVIEWER_TOUR_TARGETS.reviews;
  const steps: TourStep[] = [
    {
      id: "tabs", target: at.tabs, title: "Your reviews",
      body: office
        ? `Papers routed to ${office}, by where each review stands. The number on a tab counts its papers.`
        : "Papers where you are named as Adviser, by where each review stands. The number on a tab counts its papers.",
      items: [
        { name: "To review", text: "Waiting for you to start." },
        { name: "In review", text: "Started and not finished yet." },
        { name: "Done", text: "Finished, with how each one ended." },
      ],
    },
  ];
  if (listed) {
    steps.push({
      id: "list", target: at.list, title: "Each paper",
      body: "Open a paper to review it in the Review workspace. Each row says who wrote it, how long it has waited and when it is due.",
      items: office
        ? [
            { name: "Claim", text: `A paper offered to ${office} and held by no one shows Claim. Claim it to take the review on.` },
            ...(coordinator ? [{ name: "Assign", text: "Choose who in your office takes it instead." }] : []),
          ]
        : undefined,
    });
  }
  if (filters) {
    steps.push({
      id: "sort", target: at.sort, title: "Sort and filter",
      body: "Sort by Soonest due or Longest waiting, and turn on Overdue only to see what is late. On Done, filter by how each review ended.",
    });
  }
  if (coordinator && office) {
    steps.push(
      {
        id: "whose", target: at.whose, title: "Mine or the office's",
        body: `Mine shows the reviews you hold. All of ${office} shows every review routed to your office.`,
      },
      {
        id: "console", target: at.console, title: "Office console",
        body: "Every open review in your office and each member's load, to assign reviews and move due dates.",
      },
    );
  }
  return endWithTakeAgain(steps);
}

export function officeConsoleTourSteps({ office, workload, reviews }: {
  office: string;
  /** The Workload row is on screen. */
  workload: boolean;
  /** Open reviews are listed. */
  reviews: boolean;
}): TourStep[] {
  const at = REVIEWER_TOUR_TARGETS.officeConsole;
  const steps: TourStep[] = [];
  if (workload) {
    steps.push({
      id: "workload", target: at.workload, title: "Workload",
      body: `How many open reviews each member of ${office} holds, and how many are overdue. Someone with overdue work is highlighted.`,
    });
  }
  if (reviews) {
    steps.push(
      {
        id: "reviews", target: at.reviews, title: "Open reviews",
        body: `Every review open at ${office}: the paper, who holds it, when it is due and where it stands. Open a paper's title to read it.`,
      },
      {
        id: "acts", target: at.reviews, title: "What you can do",
        body: "Each row offers what you may do with it.",
        items: [
          { name: "Assign", text: "On a review nobody holds yet, choose who in your office takes it." },
          { name: "Reassign…", text: "In the row's More actions: give a review to someone else, with a reason." },
          { name: "Withdraw…", text: "Take the reviewer off without naming anyone else." },
          { name: "Extend due date…", text: "Give the reviewer more time, with a reason." },
        ],
      },
    );
  }
  return endWithTakeAgain(steps);
}
