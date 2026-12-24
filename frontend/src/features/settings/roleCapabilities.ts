/**
 * What each role can do, in plain words, derived from `backend/core/permissions.py`: only what is enforced
 * server-side. If a permission changes there, change it here; overstating a role leads users into a 403.
 */
export const ROLE_CAPABILITIES: Record<string, string[]> = {
  Student: [
    "Submit research disclosures and track them through review.",
    "Browse published research across the university, and ask IRIS about it.",
    "Request deletion of your own disclosure, subject to RDCO approval.",
  ],

  Adviser: [
    "Everything a student can do.",
    "Review disclosures on which you are named as adviser, and approve or return them.",
    "Accept or reject a proposal you advise.",
  ],

  RDCO: [
    "Review disclosures at the RDCO stage and approve, decline or return them.",
    "Approve or decline deletion requests from record owners.",
    "Manage the tags and classifications applied to records.",
  ],

  KTTO: [
    "Record the KTTO clearance decision on disclosures routed to your office.",
    "Return a disclosure for revision without resetting the clearances other offices have already given.",
  ],

  ITSO: [
    "Record the ITSO clearance decision on disclosures routed to your office.",
    "Return a disclosure for revision without resetting the clearances other offices have already given.",
  ],

  IERC: [
    "Record the IERC ethics clearance on disclosures that require ethics review.",
    "Return a disclosure for revision without resetting the clearances other offices have already given.",
  ],
};
