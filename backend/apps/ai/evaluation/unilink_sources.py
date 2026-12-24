"""Where UniLink's test corpus comes from (IR-1457).

Four public APIs, each read slowly and without naming the project or anybody in it.
An NSF reply carries investigators' email addresses and phone numbers, so no raw
reply is ever returned or stored: a `Listing` keeps the title, the summary and
the team as keyed hashes. Licences: docs/evaluation/unilink/LICENCES.md.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import time
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator

import httpx
from defusedxml import ElementTree as ET

from .unilink_corpus import FIELDS, UK, US, Listing, clean_text

USER_AGENT = "research-corpus-loader/1.0"
UKRI = "https://gtr.ukri.org/api/v3/awards"
NSF = "https://api.nsf.gov/services/v1/awards"
PLOS = "https://api.plos.org/search"
ARXIV = "https://oaipmh.arxiv.org/oai"
ARXIV_QUERY = "https://export.arxiv.org/api/query"

# Seconds between requests. PLOS allows ten a minute; arXiv asks for three seconds.
PAUSE = {"ukri": 0.4, "nsf": 0.4, "plos": 6.5, "arxiv": 3.5}
YEARS = (2021, 2022, 2023, 2024)


class SourceError(RuntimeError):
    """A source refused, or answered something this can't read."""


class Fetcher:
    """GET with a pause between requests and a few patient retries."""

    def __init__(self, pause: float, *, client: httpx.Client | None = None, sleep=time.sleep):
        self.client = client or httpx.Client(timeout=90, follow_redirects=True)
        self.client.headers["User-Agent"] = USER_AGENT
        self.pause, self.sleep = pause, sleep

    def get(self, url: str, params=None) -> httpx.Response:
        problem = ""
        for attempt in range(4):
            self.sleep(self.pause if not attempt else 5 * 2 ** attempt)
            try:
                reply = self.client.get(url, params=params)
            except httpx.TransportError as exc:
                problem = type(exc).__name__
                continue
            if reply.status_code == 200:
                return reply
            problem = f"HTTP {reply.status_code}"
            if reply.status_code != 429 and reply.status_code < 500:
                break
        raise SourceError(f"{url}: {problem}")


def team_hasher(salt: bytes) -> Callable[[Iterable[str]], tuple[str, ...]]:
    """Names to keyed hashes. First and last name only, so a middle initial changes nothing."""

    def hashed(names: Iterable[str]) -> tuple[str, ...]:
        out = set()
        for name in names:
            words = [w for w in re.split(r"[\s,]+", re.sub(r"\S+@\S+", "", name or "").lower())
                     if w.strip(".~")]
            if words:
                bare = f"{words[0]} {words[-1]}"
                out.add("team:" + hmac.new(salt, bare.encode(), hashlib.sha256).hexdigest()[:24])
        return tuple(sorted(out))

    return hashed


# ── UK: Gateway to Research ──────────────────────────────────────────────────

_UK_TERMS = {
    "computing": ("machine learning", "software", "algorithms"),
    "mathematics": ("algebra", "geometry", "stochastic"),
    "physics_astronomy": ("cosmology", "quantum", "particle physics"),
    "chemistry": ("catalysis", "synthesis", "molecules"),
    "materials": ("alloy", "polymer", "semiconductor"),
    "electrical_mechanical_engineering": ("robotics", "power electronics", "turbine", "vibration"),
    "civil_environmental_engineering": ("concrete", "flood", "infrastructure", "wastewater", "buildings"),
    "earth_ocean_climate": ("ocean", "climate", "volcano"),
    "ecology": ("biodiversity", "species", "ecosystem"),
    "molecular_cell_biology": ("protein", "cell division", "gene"),
    "social_economic": ("inequality", "economics", "migration", "politics"),
    "education": ("education", "teachers", "schools", "pupils", "curriculum", "literacy", "classroom",
                  "universities students"),
}
_UK_SUBJECTS = {
    "computing": ("info. & commun. technol",),
    "mathematics": ("mathematical sciences",),
    "physics_astronomy": ("astronomy", "particle", "nuclear physics", "atomic & molecular", "optics",
                          "plasma physics", "superconduct", "light-matter", "planetary science", "solar"),
    "chemistry": ("chem.", "chemical", "catalysis"),
    "materials": ("materials",),
    "electrical_mechanical_engineering": ("electrical eng", "mechanical eng", "systems eng", "robotics"),
    "civil_environmental_engineering": ("civil eng", "pollution, waste"),
    "earth_ocean_climate": ("climate", "geosciences", "marine environ", "atmospheric"),
    "ecology": ("ecol,", "terrest"),
    "molecular_cell_biology": ("cell biology", "biomolecules", "genetics", "omic sciences", "microbial"),
    "social_economic": ("economics", "sociology", "social policy", "political", "human geography",
                        "demography", "social anthropology", "development studies", "management"),
    "education": ("education",),
}


def uk_field(classifications: list[dict]) -> str:
    """The field holding most of an award's research subjects, or "" when none does."""
    shares: dict[str, float] = defaultdict(float)
    for row in classifications or []:
        if row.get("type") != "SubjectArea":
            continue
        name = (row.get("classificationText") or "").lower()
        for field, starts in _UK_SUBJECTS.items():
            if name.startswith(starts):
                shares[field] += float(row.get("percentageFunding") or 0)
                break
    best = max(shares.values(), default=0)
    if best < 50:
        return ""
    # The scarcer field wins a tie: education first.
    return next(field for field in reversed(FIELDS) if shares.get(field) == best)


def _uk_name(name: dict | None) -> str:
    return f"{(name or {}).get('firstName') or ''} {(name or {}).get('surname') or ''}"


def uk_listing(detail: dict, hashed) -> Listing:
    award = detail["awardListItem"]
    people = [_uk_name(award.get("leadPersonName"))]
    for link in detail.get("links") or []:
        if (link.get("entityLink") or {}).get("linkType") == "Person":
            people.append(_uk_name((link.get("personListItem") or {}).get("personName")))
    return Listing(
        key=f"ukri:{award['id']}", title=clean_text(award.get("projectTitle") or ""),
        text=clean_text((detail.get("projectAdditionalData") or {}).get("abstractText") or ""),
        field=uk_field(detail.get("classifications") or []), country=UK, team=hashed(people),
        licence="OGL v3.0", kind=award.get("grantCategory") or "",
    )


def ukri(fetch: Fetcher, hashed, field: str, *, per_field: int = 60) -> Iterator[Listing]:
    """Research grants the field's search terms find, kept when their subjects agree."""
    waiting: dict[tuple[str, int], list[str]] = {}
    for year in YEARS:
        for term in _UK_TERMS[field]:
            page = fetch.get(UKRI, {"query": term, "category": "Research Grant", "year": year,
                                    "pageNumber": 1}).json()
            waiting[term, year] = [row["awardListItem"]["id"] for row in page.get("awardList") or []]
    seen, kept = set(), 0
    # One from each search in turn, so no single term fills the field.
    while kept < per_field and any(waiting.values()):
        for ids in waiting.values():
            while ids and ids[0] in seen:
                ids.pop(0)
            if not ids or kept >= per_field:
                continue
            seen.add(ids[0])
            found = uk_listing(fetch.get(f"{UKRI}/{ids.pop(0)}").json(), hashed)
            if found.field == field and found.text:
                kept += 1
                yield found


# ── US: NSF Award Search ─────────────────────────────────────────────────────

_CIVIL = re.compile(r"\b(ECI|CIS|HDBE|EnvE|EnvS|NHERI)\b|civil|infrastr|hazard|environ|geotech|water", re.I)
_MECHANICAL = re.compile(r"mechan|manufact|dynamic|robot|control|thermal|fluid|combust|electron|power|"
                         r"\b(MoMS|BMMB|FRR|CCSS|EPCN|DCSD|TTP|FD)\b", re.I)
_DIVISIONS: dict[str, tuple[tuple[str, re.Pattern | None], ...]] = {
    "computing": (("05010000", None), ("05050000", None), ("05020000", None)),
    "mathematics": (("03040000", None),),
    "physics_astronomy": (("03010000", None), ("03020000", None)),
    "chemistry": (("03090000", None),),
    "materials": (("03070000", None),),
    "electrical_mechanical_engineering": (("07010000", None), ("07030000", _MECHANICAL)),
    "civil_environmental_engineering": (("07030000", _CIVIL), ("07020000", _CIVIL)),
    "earth_ocean_climate": (("06030000", None), ("06040000", None), ("06020000", None)),
    "ecology": (("08010000", None),),
    "molecular_cell_biology": (("08070000", None),),
    "social_economic": (("04050000", None), ("04040000", None)),
    "education": (("11090000", None), ("11040000", None)),
}
_QUARTERS = (("01/01", "03/31"), ("04/01", "06/30"), ("07/01", "09/30"), ("10/01", "12/31"))


def us_listing(award: dict, field: str, hashed) -> Listing:
    people = [award.get("pdPIName") or ""]
    for name in ("pi", "coPDPI"):
        value = award.get(name) or []
        people += value if isinstance(value, list) else [value]
    kind = " | ".join(str(award.get(k) or "") for k in ("transType", "fundProgramName"))
    return Listing(
        key=f"nsf:{award['id']}", title=clean_text(award.get("title") or ""),
        text=clean_text(award.get("abstractText") or ""), field=field, country=US,
        team=hashed(people), licence="US public domain (mostly)", kind=kind,
    )


def nsf(fetch: Fetcher, hashed, field: str) -> Iterator[Listing]:
    """Awards from the field's NSF divisions, a page from each quarter."""
    for division, programme in _DIVISIONS[field]:
        for year in YEARS[:3]:
            for start, end in _QUARTERS:
                reply = fetch.get(f"{NSF}.json", {
                    "org_code_div": division, "startDateStart": f"{start}/{year}",
                    "startDateEnd": f"{end}/{year}", "rpp": 25, "offset": 0}).json()
                for award in (reply.get("response") or {}).get("award") or []:
                    if programme and not programme.search(award.get("fundProgramName") or ""):
                        continue
                    if programme is _MECHANICAL and _CIVIL.search(award.get("fundProgramName") or ""):
                        continue
                    yield us_listing(award, field, hashed)


# ── open papers ──────────────────────────────────────────────────────────────

_PLOS_SUBJECTS = {
    "chemistry": ("Chemistry",),
    "civil_environmental_engineering": ("Civil engineering", "Environmental engineering"),
    "earth_ocean_climate": ("Earth sciences",),
    "ecology": ("Ecology",),
    "molecular_cell_biology": ("Cell biology", "Molecular biology"),
    "social_economic": ("Economics", "Sociology"),
    "education": ("Education", "Teachers", "Schools", "Undergraduates"),
}
_ARXIV_SETS = {
    "computing": ("cs", ("cs.",)),
    "mathematics": ("math", ("math.",)),
    "physics_astronomy": ("physics", ("astro-ph", "hep-", "quant-ph", "nucl-", "gr-qc", "physics.")),
    "materials": ("physics:cond-mat", ("cond-mat.mtrl-sci",)),
    "electrical_mechanical_engineering": ("eess", ("eess.",)),
}
_ARXIV_DAYS = ("2023-03-07", "2023-09-12", "2024-03-05", "2024-09-10")
_OPEN = {
    "creativecommons.org/licenses/by/": "CC BY",
    "creativecommons.org/licenses/by-sa/": "CC BY-SA",
    "creativecommons.org/publicdomain/zero/": "CC0",
}


def open_licence(url: str) -> str:
    """The licence's short name when it lets anyone reuse the text, else ""."""
    return next((name for part, name in _OPEN.items() if part in (url or "")), "")


def _plos_listing(doc: dict, field: str) -> Listing:
    abstract = doc.get("abstract") or ""
    return Listing(
        key=f"plos:{doc['id']}", title=clean_text(doc.get("title_display") or doc.get("title") or ""),
        text=clean_text(" ".join(abstract) if isinstance(abstract, list) else abstract),
        field=field, licence="CC BY")


def _plos_field(subjects: list[str]) -> str:
    counts = dict.fromkeys(_PLOS_SUBJECTS, 0)
    for path in subjects:
        # PLOS files education under sociology, so it is looked for first.
        for field in reversed(_PLOS_SUBJECTS):
            if any(f"/{name}/" in f"{path}/" for name in _PLOS_SUBJECTS[field]):
                counts[field] += 1
                break
    best = max(counts.values())
    return next((field for field, n in counts.items() if n == best), "") if best else ""


def plos(fetch: Fetcher, hashed, field: str) -> Iterator[Listing]:
    for name in _PLOS_SUBJECTS.get(field, ()):
        docs = fetch.get(PLOS, {
            "q": f'subject:"{name}"', "wt": "json", "rows": 100, "fl": "id,title_display,title,abstract,subject",
            "fq": ["doc_type:full", 'article_type:"Research Article"',
                   "publication_date:[2022-01-01T00:00:00Z TO 2024-12-31T00:00:00Z]"]}).json()
        for doc in docs["response"]["docs"]:
            if doc.get("abstract") and _plos_field(sorted(set(doc.get("subject") or []))) == field:
                yield _plos_listing(doc, field)


_OAI = {"a": "http://arxiv.org/OAI/arXiv/"}


def _arxiv_listings(xml: str, field: str, categories: tuple[str, ...]) -> Iterator[Listing]:
    for paper in ET.fromstring(xml).iter(f"{{{_OAI['a']}}}arXiv"):
        def text(name):
            return paper.findtext(f"a:{name}", "", _OAI).strip()

        licence = open_licence(text("license"))
        if licence and text("categories").startswith(categories) and text("created") >= "2022":
            yield Listing(key=f"arxiv:{text('id')}", title=clean_text(text("title")),
                          text=clean_text(text("abstract")), field=field, licence=licence)


def arxiv(fetch: Fetcher, hashed, field: str) -> Iterator[Listing]:
    if field not in _ARXIV_SETS:
        return
    name, categories = _ARXIV_SETS[field]
    for day in _ARXIV_DAYS:
        reply = fetch.get(ARXIV, {"verb": "ListRecords", "set": name, "from": day, "until": day,
                                  "metadataPrefix": "arXiv"})
        yield from _arxiv_listings(reply.text, field, categories)


def arxiv_authors(fetch: Fetcher, hashed, ids: list[str]) -> dict[str, tuple[str, ...]]:
    """Hashed authors of each arXiv paper, a hundred at a time."""
    atom, out = "{http://www.w3.org/2005/Atom}", {}
    for start in range(0, len(ids), 100):
        batch = ids[start:start + 100]
        reply = fetch.get(ARXIV_QUERY, {"id_list": ",".join(batch), "max_results": len(batch)})
        for entry in ET.fromstring(reply.text).iter(f"{atom}entry"):
            ident = re.sub(r"^.*/abs/|v\d+$", "", entry.findtext(f"{atom}id", ""))
            out[ident] = hashed(name.text or "" for name in entry.iter(f"{atom}name"))
    return out


SOURCES = {"ukri": ukri, "nsf": nsf, "plos": plos, "arxiv": arxiv}


def fetch_one(fetch: Fetcher, hashed, key: str, field: str) -> Listing:
    """One locked listing, read again by its identifier."""
    source, _, ident = key.partition(":")
    if source == "ukri":
        return uk_listing(fetch.get(f"{UKRI}/{ident}").json(), hashed)
    if source == "nsf":
        awards = fetch.get(f"{NSF}/{ident}.json").json()["response"]["award"]
        if awards:
            return us_listing(awards[0], field, hashed)
    elif source == "plos":
        docs = fetch.get(PLOS, {"q": f'id:"{ident}"', "wt": "json", "rows": 1,
                                "fl": "id,title_display,title,abstract"}).json()["response"]["docs"]
        if docs:
            return _plos_listing(docs[0], field)
    elif source == "arxiv":
        reply = fetch.get(ARXIV, {"verb": "GetRecord", "identifier": f"oai:arXiv.org:{ident}",
                                  "metadataPrefix": "arXiv"})
        for found in _arxiv_listings(reply.text, field, ("",)):
            return found
    raise SourceError(f"{key} is no longer listed")
