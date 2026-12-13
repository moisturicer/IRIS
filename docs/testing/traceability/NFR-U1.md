# NFR-U1

[Back to the matrix](../TRACEABILITY.md)

## NFR-U1

**Requirement:** General usability: a mean System Usability Scale (SUS) score of at least 75 across at least three role groups

**Implementation:** **IR-414 (F12) automated pre-pass**, 2026-11-01: `frontend/scripts/ir414-prepass.mjs` walked 26 screens × 5 viewports in headless Chromium, plus F6's deferred Review-section keyboard checks. It found and fixed one defect: the *Request documents* dialog left focus behind it. It found five more failures (contrast, reflow, an unlabelled textarea, unreachable scroll regions). See [`evidence/IR-414/README.md`](../evidence/IR-414/README.md)

**Evidence:**

- **Final user evaluation, 11 December 2026.** An online form with the ten SUS items, filled in after a walkthrough. The first 25 responses are counted. Mean SUS 78.3, standard deviation 19.0, 95% confidence interval 70.4 to 86.2, median 77.5; 15 of the 25 scores are 75 or above.

  | Group | Responses | Mean SUS |
  |---|---|---|
  | Students | 21 | 79.6 |
  | Faculty Advisers | 3 | 71.7 |
  | Office head | 1 | below 75 |

- The automated pre-pass above: what a browser measures, not usability.

**Limits:** One respondent answered Strongly Agree to all ten items, the reversed ones included. No office staff (ITSO, IERC, KTTO) and no RDCO staff answered. Groups of 3 and 1 give no usable interval. The responses are held outside this repository because they carry names; only counts and means are recorded here.

**Status:** **PARTIAL**. The overall mean and the Students' mean are above 75, but the other two groups are below it, so the target does not hold across three role groups.
