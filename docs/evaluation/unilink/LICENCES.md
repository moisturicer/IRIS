# UniLink's test data: sources and licences

Checked on each source's own page on 2026-12-24 (IR-1457). Nothing here trains or tunes a model: UniLink is only measured on it.

| Source | Used for | Licence | What we may do | In this repository |
|---|---|---|---|---|
| [UKRI Gateway to Research](https://gtr.ukri.org/terms-of-use-for-gtr) | 300 UK projects | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) | Copy, adapt and use commercially, if the source is credited | Identifiers and checksums |
| [NSF Award Search](https://www.nsf.gov/policies/digital) | 300 US projects | US government work. NSF says *most* of its text is free of copyright or in the public domain | Copy freely; NSF asks for credit | Identifiers and checksums, because "most" isn't "all" |
| [PLOS](https://plos.org/text-and-data-mining/) | Papers in 7 fields | CC BY | Copy and adapt, if the authors are credited | Identifiers and checksums |
| [arXiv](https://info.arxiv.org/help/license/index.html) | Papers in 5 fields | Set by each paper's authors. Only CC BY, CC BY-SA and CC0 papers are kept | As each licence says. The lock records it for every paper | Identifiers and checksums |
| [ScholarCatalyst](https://huggingface.co/datasets/ScholarCatalyst/ScholarCatalyst) | Papers to build on | **CC BY-NC 4.0** | **Non-commercial only: fine for the school paper, not for a commercial product** | Question ids and file checksums |
| [CPR-Dataset](https://huggingface.co/datasets/CPR-Dataset/CPR-Dataset) | Search and reranking | ODC-BY for the dataset. Each abstract keeps its publisher's licence, so the dataset leaves out those it may not share | Copy and adapt the dataset, if it is credited | Question ids and file checksums |

**Credit to give in the paper**

- Contains public sector information licensed under the Open Government Licence v3.0 (UKRI Gateway to Research).
- Award summaries from the US National Science Foundation's Award Search.
- PLOS and arXiv authors, by the identifiers in the lock.
- ScholarCatalyst and CPR-Dataset, by their dataset pages and the revisions in the lock.

**How it is read.** Through each source's own public API, slowly, once, and with a client name that says nothing about us (`research-corpus-loader/1.0`). The Gateway's `robots.txt` asks search-engine crawlers to stay out of `/api`; its documentation offers that API to programs, and the loader uses it that way.

**People.** Award listings name researchers, and NSF's replies carry emails and phone numbers. The loader drops both before anything is written. It keeps researchers' names only as keyed hashes in the local cache, to check that no team is in both the development and the test set. The key is random, stays in that folder, and nothing about a person is in the lock.

**One limit to know about.** All of this is public UK, US or journal text, so no result on it says anything about CIT-U research ([ADR-023](../../adr/023-retrieval-quality-evaluation.md)).
