"""UniLink's test corpus: cleaning, merging, choosing and splitting (IR-1457).

Pure functions over listings already fetched by `unilink_sources`. Nothing here
opens a connection, reads the database or calls a model. The corpus is public
award summaries and open papers, so a result on it is never a finding about
CIT-U research (ADR-023).
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field as dc_field, replace

UK, US = "UK", "US"
DEVELOPMENT, TEST = "development", "test"

FIELDS = {
    "computing": "Computing",
    "mathematics": "Mathematics",
    "physics_astronomy": "Physics and astronomy",
    "chemistry": "Chemistry",
    "materials": "Materials",
    "electrical_mechanical_engineering": "Electrical and mechanical engineering",
    "civil_environmental_engineering": "Civil and environmental engineering",
    "earth_ocean_climate": "Earth, ocean and climate",
    "ecology": "Ecology",
    "molecular_cell_biology": "Molecular and cell biology",
    "social_economic": "Social and economic sciences",
    "education": "Education",
}
PER_FIELD = 25
#: Few UK summaries name something they need, and a hundred of the 300 must.
UK_WITH_NEED = 14
MIN_WORDS = 120
MIN_WORDS_HIDDEN = 100
SEED = "unilink-corpus-v1"
SCHEMA = "unilink-corpus-lock-1"

# The ticket's table. Hidden needs keep the test set's 2:1 UK to US in development.
SIZES = {
    DEVELOPMENT: {"main": {UK: 5, US: 5}, "hidden": {UK: 20, US: 10}, "volunteer": 5,
                  "cpr": 130, "scholarcatalyst": 57},
    TEST: {"main": {UK: 15, US: 15}, "hidden": {UK: 80, US: 40}, "volunteer": 15,
           "cpr": 260, "scholarcatalyst": 150},
}


class CorpusError(ValueError):
    """The corpus can't be built or doesn't match its lock."""


@dataclass(frozen=True)
class Listing:
    """One award or paper as its source lists it. `team` holds hashes, never names."""

    key: str
    title: str
    text: str
    field: str
    country: str = ""
    team: tuple[str, ...] = ()
    licence: str = ""
    kind: str = ""


@dataclass(frozen=True)
class Project:
    """One award, however many listings it came from."""

    key: str
    title: str
    text: str
    field: str
    country: str
    team: tuple[str, ...]
    listings: tuple[str, ...]


@dataclass
class Corpus:
    projects: list[Project]
    papers: list[Listing]
    benchmarks: dict = dc_field(default_factory=dict)


@dataclass(frozen=True)
class Need:
    """A resource the summary says the project uses. A draft until a person checks it."""

    type: str
    what: str
    terms: tuple[str, ...]


@dataclass(frozen=True)
class Item:
    """Something a split places on one side."""

    key: str
    stratum: str
    groups: frozenset = frozenset()
    tags: frozenset = frozenset()


@dataclass(frozen=True)
class Quota:
    side: str
    name: str
    tag: str
    size: int


# ── cleaning ─────────────────────────────────────────────────────────────────

_NSF_CLOSING = re.compile(
    r"this award reflects nsf'?s statutory mission and has been deemed worthy of support"
    r".{0,40}?evaluation using the foundation'?s intellectual merit and broader impacts"
    r"(?:\s+review)?\s+criteria\.?", re.I | re.S)
_NOT_RESEARCH = re.compile(
    r"\b(workshops?|conferences?|symposi(?:um|a)|fellow(?:ship)?s?|summer school|studentships?|"
    r"travel (?:support|grants?|awards?)|doctoral (?:training|dissertation|consortium)|"
    r"dissertation (?:research|improvement)|ddri[gs]?|reu site|ret site|planning grant|"
    r"network(?:ing)? (?:grant|event)|meetings?|seminars?|scholarships?|impact acceleration|"
    r"i-corps|sbir|sttr)\b", re.I)
_PREFIX = re.compile(
    r"^\s*(?:(?:collaborative research|collaborative proposal|rui|career|eager|rapid|goali|"
    r"crii|cds&e|nsf-\w+|[a-z&/ -]{2,30}: ?(?:small|medium|large|core))\s*:\s*)+", re.I)


def clean_text(raw: str) -> str:
    """Plain text with NSF's standard closing paragraph removed."""
    text = re.sub(r"<\s*(?:br|/p|/div)\s*/?\s*>", "\n", raw or "", flags=re.I)
    text = html.unescape(re.sub(r"</?[a-zA-Z][^<>]*>", "", text))
    text = text.replace("\u2019", "'").replace("\u00a0", " ")
    text = _NSF_CLOSING.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def is_research(listing: Listing) -> bool:
    """A research project long enough to read: no workshop, fellowship or similar."""
    if _NOT_RESEARCH.search(listing.title) or _NOT_RESEARCH.search(listing.kind):
        return False
    return len(clean_text(listing.text).split()) >= MIN_WORDS


def checksum(title: str, text: str) -> str:
    return hashlib.sha256(f"{title.strip()}\n{text}".encode()).hexdigest()


def _order(seed: str, key: str) -> str:
    return hashlib.sha256(f"{seed}|{key}".encode()).hexdigest()


# ── merging ──────────────────────────────────────────────────────────────────

class _Groups:
    def __init__(self, count: int):
        self.parent = list(range(count))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def join(self, i: int, j: int) -> None:
        a, b = sorted((self.find(i), self.find(j)))
        self.parent[b] = a


def _title_key(title: str) -> str:
    bare = _PREFIX.sub("", clean_text(title))
    return re.sub(r"[^a-z0-9]+", " ", bare.lower()).strip()


def _shingles(text: str, size: int = 5) -> set[int]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {hash(tuple(words[i:i + size])) for i in range(max(1, len(words) - size + 1))}


def merge_listings(listings, *, overlap: float = 0.6) -> list[Project]:
    """One project for all the listings of one award.

    Linked awards share a title or most of their text. The project keeps every
    listing's key and the whole team, so none of them can appear on the other side.
    """
    rows = sorted((replace(row, text=clean_text(row.text)) for row in listings), key=lambda r: r.key)
    groups = _Groups(len(rows))
    seen: dict[str, int] = {}
    holders: dict[int, list[int]] = defaultdict(list)
    sets = []
    for i, row in enumerate(rows):
        groups.join(i, seen.setdefault(f"key:{row.key}", i))
        groups.join(i, seen.setdefault(f"title:{_title_key(row.title)}", i))
        shingles = _shingles(row.text)
        shared: dict[int, int] = defaultdict(int)
        for shingle in shingles:
            for other in holders[shingle]:
                shared[other] += 1
            holders[shingle].append(i)
        for other, count in shared.items():
            # Of the shorter text, so a summary with an added paragraph still matches.
            if count >= overlap * min(len(shingles), len(sets[other])):
                groups.join(i, other)
        sets.append(shingles)
    members = defaultdict(list)
    for i, row in enumerate(rows):
        members[groups.find(i)].append(row)
    projects = []
    for rows_of_one in members.values():
        first = rows_of_one[0]
        projects.append(Project(
            key=first.key, title=clean_text(first.title), text=first.text, field=first.field,
            country=first.country,
            team=tuple(sorted({name for row in rows_of_one for name in row.team})),
            listings=tuple(sorted({row.key for row in rows_of_one})),
        ))
    return projects


def choose(rows, *, per_field: int = PER_FIELD, seed: str = SEED, first=frozenset(), at_most: int = 0) -> list:
    """`per_field` rows of every field, in an order nobody picked.

    Up to `at_most` of the keys in `first` are taken before the others.
    """
    by_field = defaultdict(list)
    for row in rows:
        by_field[row.field].append(row)
    short = {name: len(by_field[name]) for name in FIELDS if len(by_field[name]) < per_field}
    if short:
        raise CorpusError(f"too few to choose {per_field} per field: {short}")
    chosen = []
    for name in FIELDS:
        rows = sorted(by_field[name], key=lambda r: _order(seed, r.key))
        early = [row for row in rows if row.key in first][:at_most]
        chosen += (early + [row for row in rows if row not in early])[:per_field]
    return chosen


def build_corpus(listings) -> Corpus:
    """300 UK projects, 300 US projects and 300 papers out of everything fetched."""
    rows = [row for row in listings if is_research(row)]
    awards = merge_listings(row for row in rows if row.country)
    papers, titles = [], set()
    for row in sorted((r for r in rows if not r.country), key=lambda r: r.key):
        if _title_key(row.title) not in titles:
            titles.add(_title_key(row.title))
            papers.append(row)
    named = {p.key for p in awards if p.country == UK and propose_needs(p)}
    return Corpus(
        projects=[p for country in (UK, US) for p in choose(
            [a for a in awards if a.country == country], first=named, at_most=UK_WITH_NEED)],
        papers=choose(papers))


def corpus_from_lock(lock: dict, listings) -> Corpus:
    """The locked projects and papers, out of whatever has been fetched."""
    have = {row.key: replace(row, title=clean_text(row.title), text=clean_text(row.text)) for row in listings}
    projects = []
    for row in lock["projects"]:
        linked = [have[key] for key in row["listings"] if key in have]
        if row["key"] in have:
            first = have[row["key"]]
            projects.append(Project(row["key"], first.title, first.text, row["field"], row["country"],
                                    tuple(sorted({name for one in linked for name in one.team})),
                                    tuple(row["listings"])))
    papers = [replace(have[row["key"]], field=row["field"]) for row in lock["papers"] if row["key"] in have]
    return Corpus(projects, papers, lock["benchmarks"])


# ── hidden needs ─────────────────────────────────────────────────────────────

_NEEDS = {
    "equipment": r"(?:cryo-?)?(?:electron|atomic force|confocal|fluorescence) microscop(?:y|es?)|"
                 r"mass spectromet(?:ry|ers?)|synchrotron|telescopes?|supercomputers?|"
                 r"high[- ]performance comput(?:ing|ers?)|nuclear magnetic resonance|x-ray diffraction|"
                 r"wind tunnels?|lidar|radar|drones?|unmanned aerial vehicles?|sensor networks?|"
                 r"seismometers?|research vessels?|3d print(?:ing|ers?)|particle accelerators?|lasers?|"
                 r"x-ray (?:imaging|scattering|tomography|crystallography)|neutron scattering|"
                 r"(?:raman|infrared|optical) spectroscopy|smart ?phones?|wearable (?:sensors?|devices?)|"
                 r"(?:low-cost |environmental )?sensors|gpus?",
    "data": r"satellite (?:imagery|data|observations?|images)|remote sensing data|census data|"
            r"administrative (?:data|records)|longitudinal (?:data|survey)|survey data|"
            r"(?:genome|genomic|sequencing|rna-seq|transcriptomic) data|clinical data|"
            r"electronic health records|archival (?:records|data|materials|research)|"
            r"historical records|field (?:observations|measurements)|long-term (?:data|datasets)|"
            r"ice cores?|sediment cores?|video recordings|experimental data|observational data|"
            r"(?:large|existing|open) data ?sets|fossil records?|household surveys?|climate models?|"
            r"social media data|weather data|oral histor(?:y|ies)|(?:national|international) surveys?",
    "method": r"machine[- ]learning|deep learning|artificial intelligence|finite element|"
              r"molecular dynamics|density functional theory|randomi[sz]ed controlled trials?|"
              r"agent-based model(?:s|l?ing)?|(?:semi-structured |qualitative )?interviews|focus groups|"
              r"stable isotopes?|crispr|ethnograph(?:y|ic fieldwork)|numerical simulations?|"
              r"case studies|bayesian (?:infer\w+|methods|statistics)|computer simulations?|"
              r"(?:mathematical|computational|statistical) model(?:s|l?ing)|gene editing|genome sequencing|"
              r"field ?work|surveys|laboratory experiments|field experiments|computer vision|"
              r"uncertainty quantification|systematic review|life cycle assessment",
    "access": r"museum collections?|natural history collections?|herbari(?:um|a)|field sites?|"
              r"(?:indigenous|local|rural) communities|school districts?|"
              r"community colleges?|(?:industrial|industry|commercial|clinical) partners?|"
              r"farmers|clinicians|hospitals|school pupils|schoolchildren|local authorities|water companies|"
              r"botanic(?:al)? gardens?",
    "software": r"open[- ]source (?:software|code|tools?|packages?)|software (?:packages?|tools?|library|"
                r"libraries|platform)|web[- ]based (?:platform|tools?)|online platform|"
                r"mobile apps?|computational tools?",
    "channel": r"policy[- ]?makers|museum exhibits?|science cent(?:er|re)s?|public outreach|"
               r"(?:k-12|school) teachers|practitioners|charities|exhibitions?|"
               r"non-?governmental organi[sz]ations|citizen scien(?:ce|tists)",
    "expertise": r"(?:(?<=expertise in )|(?<=experts in ))(?!order |the |a |an |both |all |various |this |these |their |those |new |"
                 r"(?!engineering)\w+ing |\w+ fields )"
                 # A whole phrase or nothing: half of one names no field.
                 r"[a-z][a-z-]{4,}(?: (?!(?:and|or|to|for|in|with|from|at|will|who|that)\b)[a-z][a-z-]+){0,3}"
                 r"(?=[.,;:)]| (?:and|or|to|for|in|with|from|at|will|who|that)\b)",
}
_NEED_PATTERNS = {kind: re.compile(rf"(?<![\w-])(?:{pattern})(?![\w-])", re.I)
                  for kind, pattern in _NEEDS.items()}
#: A sentence on what this project does or needs, not on the world around it.
_OWN_WORK = re.compile(
    r"\b(?:we|our)\b.*\b(?:us(?:e|es|ing)|appl(?:y|ying)|combin\w+|develop\w*|employ\w*|need\w*|requir\w+|access|"
    r"collaborat\w+|work(?:ing)? with|rely|exploit\w*|run|measur\w+|record\w*|perform\w*|conduct\w*|carry out|collect\w*|analy[sz]\w+|"
    r"partner\w*|build\w*|through|via)\b|"
    r"\b(?:this|the) (?:project|research|proposal|work|program(?:me)?|study|team|researchers|investigators|pis?)\b.*"
    r"\b(?:us(?:es?|ing)|appl(?:y|ies)|combin\w+|employ\w*|need\w*|requir\w+|bring\w*|collaborat\w+|develops?|will)\b|"
    r"\b(?:will|to) (?:be )?(?:used?|combined?|appl(?:y|ied)|perform(?:ed)?|conduct(?:ed)?|collect(?:ed)?)\b", re.I | re.S)
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])")


def _loose(term: str) -> re.Pattern:
    """`term` whatever its case, hyphens or plural."""
    words = [re.escape(word.rstrip("s") if len(word) > 4 else word)
             for word in re.split(r"[\s-]+", term.strip().lower())]
    return re.compile(rf"(?<!\w){'[- ]?'.join(words)}\w{{0,3}}(?!\w)", re.I)


def mentions(text: str, terms) -> bool:
    return any(_loose(term).search(text) for term in terms)


def hide(text: str, terms) -> str:
    """The summary without any sentence that mentions `terms`.

    Refused when a mention survives or too little is left, because a need still in
    the text isn't hidden and a stub has gaps of its own.
    """
    left = " ".join(s for s in _SENTENCE.split(text) if not mentions(s, terms))
    if mentions(left, terms):
        raise CorpusError("the need is still mentioned after hiding it")
    if len(left.split()) < MIN_WORDS_HIDDEN or len(left.split()) < 0.6 * len(text.split()):
        raise CorpusError("too little of the summary is left once the need is hidden")
    if left == text:
        raise CorpusError("the summary never mentions the need")
    return left


def propose_needs(project: Project) -> list[Need]:
    """Needs the summary names, at most one per type. Drafts: a person checks each."""
    found = []
    for kind, pattern in _NEED_PATTERNS.items():
        own = (s for s in _SENTENCE.split(project.text) if _OWN_WORK.search(s))
        for match in (m for sentence in own for m in pattern.finditer(sentence)):
            what = match.group(0)
            terms = [what]
            short = re.search(rf"{re.escape(what)}\s*\(([A-Z][\w-]{{1,8}})\)", project.text)
            if short:
                terms.append(short.group(1))
            if mentions(project.title, terms):
                continue
            try:
                hide(project.text, terms)
            except CorpusError:
                continue
            found.append(Need(kind, what, tuple(terms)))
            break
    return found


# ── splitting ────────────────────────────────────────────────────────────────

def _linked(rows) -> _Groups:
    groups, first = _Groups(len(rows)), {}
    for i, row in enumerate(rows):
        for group in row.groups:
            groups.join(i, first.setdefault(group, i))
    return groups


def halve(items, size: int, *, seed: str = SEED) -> tuple[list[str], list[str]]:
    """Every item on one of two sides, exactly `size` on the first and nothing linked apart."""
    rows = sorted(items, key=lambda item: _order(seed, item.key))
    groups, members = _linked(rows), defaultdict(list)
    for i, row in enumerate(rows):
        members[groups.find(i)].append(row.key)
    # reach[n]: linked groups adding up to n items, the first way found in seed order.
    reach: dict[int, list[int]] = {0: []}
    for root, keys in members.items():
        for total, roots in list(reach.items()):
            if total + len(keys) <= size:
                reach.setdefault(total + len(keys), [*roots, root])
    if size not in reach:
        raise CorpusError(f"no {size} of {len(rows)} can be set apart without sharing a source")
    chosen = {key for root in reach[size] for key in members[root]}
    return [r.key for r in rows if r.key in chosen], [r.key for r in rows if r.key not in chosen]


def split(items, quotas, *, seed: str = SEED) -> dict[tuple[str, str], list[str]]:
    """Fill each quota so that nothing linked is on both sides.

    Two items are linked when they share a group (an award listing, a researcher, a
    volunteer, a base paper), directly or through others. Each quota takes its
    strata in turn, so it covers as many fields as it can.
    """
    rows = sorted(items, key=lambda item: _order(seed, item.key))
    if len({row.key for row in rows}) != len(rows):
        raise CorpusError("two items share a key")
    groups = _linked(rows)
    side_of, used, out = {}, set(), {}
    for quota in quotas:
        waiting = defaultdict(list)
        for i, row in enumerate(rows):
            if quota.tag in row.tags:
                waiting[row.stratum].append(i)
        order = sorted(waiting, key=lambda name: _order(f"{seed}|{quota.side}|{quota.name}", name))
        picked: list[str] = []
        while len(picked) < quota.size and any(waiting.values()):
            for name in order:
                while waiting[name] and len(picked) < quota.size:
                    i = waiting[name].pop(0)
                    if i in used or side_of.get(groups.find(i), quota.side) != quota.side:
                        continue
                    side_of[groups.find(i)] = quota.side
                    used.add(i)
                    picked.append(rows[i].key)
                    break
        if len(picked) < quota.size:
            raise CorpusError(
                f"{quota.side} {quota.name}: {len(picked)} of {quota.size} without sharing a source")
        out[quota.side, quota.name] = picked
    return out


def crossings(sides: dict[str, list[str]], items) -> set[str]:
    """Groups with an item in more than one side. Empty is the only good answer."""
    groups_of = {item.key: item.groups | {f"item:{item.key}"} for item in items}
    seen: dict[str, str] = {}
    crossed = set()
    for side, keys in sides.items():
        for key in keys:
            for group in groups_of[key]:
                if seen.setdefault(group, side) != side:
                    crossed.add(group)
    return crossed


def project_items(projects, needs: dict[str, Need]) -> list[Item]:
    """Projects as split items. A project with a need is tagged with its country and need."""
    return [Item(
        key=p.key, stratum=p.field, groups=frozenset(p.team) | frozenset(p.listings),
        tags=frozenset({p.country} | ({f"{p.country}-need"} if p.key in needs else set())),
    ) for p in projects]


def input_quotas() -> list[Quota]:
    """The ticket's inputs, scarcest first."""
    quotas = []
    for side in (TEST, DEVELOPMENT):
        for country, size in SIZES[side]["hidden"].items():
            quotas.append(Quota(side, f"hidden-{country}", f"{country}-need", size))
    for side in (TEST, DEVELOPMENT):
        for country, size in SIZES[side]["main"].items():
            quotas.append(Quota(side, f"main-{country}", country, size))
    return quotas


def pick_needs(projects, *, seed: str = SEED) -> dict[str, Need]:
    """One need per project that names any, spread evenly over the seven types."""
    counts: dict[str, int] = defaultdict(int)
    chosen = {}
    for project in sorted(projects, key=lambda p: _order(seed, p.key)):
        options = propose_needs(project)
        if options:
            need = min(options, key=lambda n: (counts[n.type], n.type))
            counts[need.type] += 1
            chosen[project.key] = need
    return chosen


# ── the lock ─────────────────────────────────────────────────────────────────

def _digest(lock: dict) -> str:
    body = {key: value for key, value in lock.items() if key != "digest"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def _hidden_row(project: Project, need: Need) -> dict:
    return {"key": project.key, "need": {"type": need.type, "what": need.what, "terms": list(need.terms)},
            "sha256": checksum(project.title, hide(project.text, need.terms)), "checked_by": None}


def build_lock(corpus: Corpus, *, created: str) -> dict:
    """Which project and paper is where, by identifier and checksum, with no text in it."""
    needs = pick_needs(corpus.projects)
    items = project_items(corpus.projects, needs)
    placed = split(items, input_quotas())
    by_key = {p.key: p for p in corpus.projects}
    sides = {side: [k for (s, _), keys in placed.items() if s == side for k in keys]
             for side in (DEVELOPMENT, TEST)}
    crossed = crossings(sides, items)
    if crossed:
        raise CorpusError(f"{len(crossed)} sources are on both sides")

    inputs = {}
    for side in (DEVELOPMENT, TEST):
        inputs[side] = {
            "main": [key for country in (UK, US) for key in placed[side, f"main-{country}"]],
            "hidden": [_hidden_row(by_key[key], needs[key]) for country in (UK, US) for key in placed[side, f"hidden-{country}"]],
            "volunteer": {"needed": SIZES[side]["volunteer"], "ideas": []},
        }
    lock = {
        "schema": SCHEMA, "seed": SEED, "created": created,
        "projects": [{"key": p.key, "listings": list(p.listings), "country": p.country,
                      "field": p.field, "sha256": checksum(p.title, p.text)} for p in corpus.projects],
        "papers": [{"key": p.key, "field": p.field, "licence": p.licence,
                    "sha256": checksum(clean_text(p.title), clean_text(p.text))} for p in corpus.papers],
        "inputs": inputs,
        "benchmarks": corpus.benchmarks,
    }
    return {**lock, "digest": _digest(lock)}


def lock_problems(lock: dict, corpus: Corpus | None = None) -> list[str]:
    """Why `lock` can't be used, or doesn't describe `corpus`. Empty means it can."""
    problems = []
    if lock.get("schema") != SCHEMA:
        return [f"the lock's schema is not {SCHEMA}"]
    if lock.get("digest") != _digest(lock):
        problems.append("the lock was edited after it was written")
    inputs = lock["inputs"]
    sides = {side: inputs[side]["main"] + [row["key"] for row in inputs[side]["hidden"]]
             for side in (DEVELOPMENT, TEST)}
    keys = [key for rows in sides.values() for key in rows]
    if len(set(keys)) != len(keys):
        problems.append("an input is used twice")
    known = {row["key"] for row in lock["projects"]}
    if set(keys) - known:
        problems.append("an input is not among the projects")
    listings = [key for row in lock["projects"] for key in row["listings"]]
    if len(set(listings)) != len(listings):
        problems.append("one listing belongs to two projects")
    if corpus is None:
        return problems
    for name, rows in (("projects", corpus.projects), ("papers", corpus.papers)):
        have = {row.key: checksum(clean_text(row.title), clean_text(row.text)) for row in rows}
        missing = [row["key"] for row in lock[name] if row["key"] not in have]
        changed = [row["key"] for row in lock[name]
                   if row["key"] in have and have[row["key"]] != row["sha256"]]
        if missing:
            problems.append(f"{len(missing)} {name} are missing, e.g. {missing[0]}")
        if changed:
            problems.append(f"{len(changed)} {name} changed since the lock, e.g. {changed[0]}")
    if not problems and crossings(sides, project_items(corpus.projects, {})):
        problems.append("a source is on both sides")
    return problems


def apply_need_checks(lock: dict, corpus: Corpus, accepted: dict[str, bool], by: str) -> dict:
    """The lock with a person's answers. A refused need is replaced by another award, itself unchecked.

    `by` is a rater's code, never a name.
    """
    lock = json.loads(json.dumps(lock))
    needs, by_key = pick_needs(corpus.projects), {p.key: p for p in corpus.projects}
    items = project_items(corpus.projects, needs)
    refused = lock.setdefault("refused_needs", [])
    refused += [key for key, fine in accepted.items() if not fine and key not in refused]

    def keys(side):
        return lock["inputs"][side]["main"] + [row["key"] for row in lock["inputs"][side]["hidden"]]

    for side in (DEVELOPMENT, TEST):
        rows = lock["inputs"][side]["hidden"]
        for i, row in enumerate(rows):
            if accepted.get(row["key"]):
                row["checked_by"] = by
            if row["key"] not in refused:
                continue
            for other in sorted(needs, key=lambda key: _order(lock["seed"], key)):
                if (by_key[other].country != by_key[row["key"]].country or other in refused
                        or other in keys(DEVELOPMENT) + keys(TEST)):
                    continue
                rows[i] = _hidden_row(by_key[other], needs[other])
                if not crossings({s: keys(s) for s in (DEVELOPMENT, TEST)}, items):
                    break
                rows[i] = row
            else:
                raise CorpusError(f"no {by_key[row['key']].country} award is left to replace {row['key']}")
    lock["digest"] = _digest(lock)
    return lock


def add_volunteer_ideas(lock: dict, ideas: list[dict]) -> dict:
    """The lock with `ideas` placed, no volunteer on both sides.

    Each idea is `{key, volunteer, field, title, text}`; `volunteer` is a code, never a
    name, and `field` one of ours, so its own field can be left out like any award's.
    Only the key, field and checksum are kept.
    """
    lost = [row["key"] for row in ideas if row.get("field") not in FIELDS]
    if lost:
        raise CorpusError(f"{', '.join(lost)}: `field` must be one of {', '.join(FIELDS)}")
    if any(lock["inputs"][side]["volunteer"]["ideas"] for side in (DEVELOPMENT, TEST)):
        raise CorpusError("the volunteer ideas are already locked")
    items = [Item(row["key"], "idea", frozenset({f"volunteer:{row['volunteer']}"}), frozenset({"idea"}))
             for row in ideas]
    placed = split(items, [Quota(side, "volunteer", "idea", SIZES[side]["volunteer"])
                           for side in (TEST, DEVELOPMENT)])
    by_key = {row["key"]: row for row in ideas}
    inputs = {side: {**lock["inputs"][side], "volunteer": {
        "needed": SIZES[side]["volunteer"],
        "ideas": [{"key": key, "field": by_key[key]["field"], "sha256": checksum(clean_text(by_key[key]["title"]),
                                                    clean_text(by_key[key]["text"]))}
                  for key in placed[side, "volunteer"]],
    }} for side in (DEVELOPMENT, TEST)}
    updated = {**lock, "inputs": inputs}
    return {**updated, "digest": _digest(updated)}
