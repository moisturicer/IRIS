import logo from "@/assets/images/cit-logo.png";
import seal from "@/assets/images/cit-seal.png";

/**
 * The institution this deployment serves (IR-768), the one place the interface reads it from. ADR-005
 * gives every institution its own deployment. Copy that needs no name stays neutral.
 */
export interface Institution {
  name: string;
  shortName: string;
  logo: string;
  /** Square emblem, for widths below 480 px where the full logo's words are unreadable (IR-1098). */
  seal: string;
  emailDomain: string;
}

export const INSTITUTION: Institution = {
  name: "Cebu Institute of Technology – University",
  shortName: "CIT-U",
  logo,
  seal,
  emailDomain: "cit.edu",
};
