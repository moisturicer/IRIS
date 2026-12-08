/**
 * RDCO's Setup tour and the System Admin's Users, Retention and Audit Log
 * tours' steps (IR-1394). Who is offered each is the tour table's
 * (`tourPages.ts`): the roles each page is shown to.
 *
 * As with the other tours, each builder writes only what is on screen: the
 * page passes what it has, and a step whose target is not reachable drops out.
 * Copy uses the words the page's own controls use. Targets are DOM ids the
 * pages put on their controls.
 */
import type { TourStep } from "@/components/tour/types";
import { endWithTakeAgain } from "@/features/onboarding/tourPages";

export const STAFF_TOUR_TARGETS = {
  setup: {
    sections: "tour-setup-sections",
    types: "tour-setup-types",
    requirements: "tour-setup-requirements",
  },
  users: {
    filters: "tour-users-filters",
    list: "tour-users-list",
  },
  retention: {
    warning: "tour-retention-warning",
    periods: "tour-retention-periods",
  },
  audit: {
    filters: "tour-audit-filters",
    list: "tour-audit-list",
  },
} as const;

export function setupTourSteps({ requirements }: {
  /** The Requirements & Templates section is open, with a record type chosen. */
  requirements: boolean;
}): TourStep[] {
  const at = STAFF_TOUR_TARGETS.setup;
  const steps: TourStep[] = [{
    id: "sections", target: at.sections, title: "Setup's sections",
    body: "Changes here show at once wherever they appear.",
    items: [
      { name: "Requirements & Templates", text: "What each record type asks for, and the forms people download." },
      { name: "Areas", text: "The topics papers, Calls and interests are tagged with." },
      { name: "Notice", text: "The data notice everyone reads and agrees to." },
    ],
  }];
  if (requirements) {
    steps.push(
      {
        id: "types", target: at.types, title: "Record types",
        body: "Choose a record type to set what it asks for. New record type adds one of your own, which follows the Thesis / Research review steps. One you added can be renamed or retired; the defaults can't.",
      },
      {
        id: "requirements", target: at.requirements, title: "Requirements & Templates",
        body: "Each requirement is a form or file people send with a paper, after the Manuscript, which always comes first. Required and Optional are labels: they tell people what RDCO expects and never stop anyone submitting.",
        items: [
          { name: "Add a requirement", text: "Adds one at the end; move it up or down after." },
          { name: "Template", text: "A file people download and fill in, up to 50 MB." },
        ],
      },
    );
  }
  return endWithTakeAgain(steps);
}

export function usersTourSteps({ listed }: {
  /** An account is listed, so its row's Actions menu is on screen. */
  listed: boolean;
}): TourStep[] {
  const at = STAFF_TOUR_TARGETS.users;
  const steps: TourStep[] = [
    {
      id: "filters", target: at.filters, title: "Find someone",
      body: "Search by name or email, then Filter. Role narrows the list to Students, Advisers or Office staff.",
    },
    {
      id: "list", target: at.list, title: "Every account",
      body: "Each row shows the person's role, their college or department, and whether the account is Active, Inactive or Locked. Unverified means they haven't verified their account yet.",
    },
  ];
  if (listed) {
    steps.push({
      id: "actions", target: at.list, title: "What you can do",
      body: "Each row's Actions menu holds what you may do to that account. Your own row has none.",
      items: [
        { name: "Change role", text: "Gives the account another role." },
        { name: "Make coordinator", text: "Lets an office member assign that office's reviewers." },
        { name: "Lock", text: "Stops the account signing in until you unlock it." },
      ],
    });
  }
  return endWithTakeAgain(steps);
}

export function retentionTourSteps({ listed }: {
  /** The retention periods have loaded. */
  listed: boolean;
}): TourStep[] {
  const at = STAFF_TOUR_TARGETS.retention;
  const steps: TourStep[] = [{
    id: "warning", target: at.warning, title: "A blank period erases nothing",
    body: "Every period starts blank. Enter one only after the data protection officer has approved it: the cleanup runs every day, and what it erases can't be recovered.",
  }];
  if (listed) {
    steps.push({
      id: "periods", target: at.periods, title: "Each kind of data",
      body: "Each shows what the cleanup erases, its period and when the cleanup last ran. Save period sets a new one; if that would erase data already older than it, IRIS asks first.",
    });
  }
  return endWithTakeAgain(steps);
}

export function auditTourSteps(): TourStep[] {
  const at = STAFF_TOUR_TARGETS.audit;
  return endWithTakeAgain([
    {
      id: "filters", target: at.filters, title: "Filter the log",
      body: "Choose an event type, a record, an actor or dates, then Filter.",
      items: [{ name: "Export CSV", text: "Every event matching the applied filters, across all pages." }],
    },
    {
      id: "list", target: at.list, title: "Events",
      body: "Read-only: nothing here can be changed, and the cleanup never erases it. Only events IRIS observed are shown, so a missing one doesn't prove nothing happened.",
    },
  ]);
}
