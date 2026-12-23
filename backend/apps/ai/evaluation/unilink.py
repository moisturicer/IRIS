"""What UniLink is measured on, and the pass marks fixed before the test run (IR-1457). Pure.

People's verdicts arrive as booleans, already reduced to a majority. Everything is averaged
within an input first, so an input with many gaps counts once in every comparison.
Public UK and US awards only: never a finding about CIT-U research (ADR-023).
"""

from __future__ import annotations

from collections import Counter
from typing import Hashable, Iterable, Mapping, Optional, Sequence

from .stats import alternative_annotator_test, holm, paired_permutation, paired_t_interval, wilson

SIMILARITY, ONE_PROMPT, UNILINK = "similarity", "one_prompt", "unilink"
SYSTEMS = (SIMILARITY, ONE_PROMPT, UNILINK)

KEYWORD, MEANING, MERGED, RERANKED = "keyword", "meaning", "merged", "reranked"
SEARCH_ARMS = (KEYWORD, MEANING, MERGED, RERANKED)

UK, US = "UK", "US"
FULL, PARTIAL, NONE = "full", "partial", "none"
COVERAGE = (NONE, PARTIAL, FULL)

SUGGESTIONS = 3
SEARCH_DEPTH = 10
PAPER_DEPTH = 5
ALPHA = 0.05

#: IR-1457's table. Never changed after a test run.
PASS_MARKS = {
    "offers_real": {"share": 0.80, "low": 0.70},
    "hidden_needs_found": {"share": 0.30, "false_alarms": 0.15},
    "gaps_real": {"share": 0.60, "low": 0.50},
    "right_paper": {"share": 0.40},
    "judge": {"changed": 0.10},
    "reasons_supported": {"share": 0.90},
    "papers_marks": {"benchmark": 0.50, "raters": 0.60},
    "speed_and_cost": {"runs": 0.95, "gaps_seconds": 120, "matches_seconds": 240, "usd": 0.60},
}


class MeasureError(ValueError):
    """The results cannot be compared honestly: say why."""


# -- building blocks ----------------------------------------------------------------


def majority(votes: Iterable[Hashable]) -> Optional[Hashable]:
    """The answer more than half gave, or None. A tie is not a yes."""
    votes = list(votes)
    if not votes:
        return None
    value, count = Counter(votes).most_common(1)[0]
    return value if count * 2 > len(votes) else None


def share(by_input: Mapping[str, Sequence[bool]]) -> dict:
    """Yes over everything rated, its Wilson interval, and the average input's share."""
    yes = sum(sum(map(bool, flags)) for flags in by_input.values())
    total = sum(len(flags) for flags in by_input.values())
    low, high = wilson(yes, total)
    each = [sum(map(bool, flags)) / len(flags) for flags in by_input.values() if flags]
    return {"yes": yes, "total": total, "value": yes / total if total else None,
            "low": low, "high": high, "inputs": len(each),
            "per_input": sum(each) / len(each) if each else None}


def compare(ours: Mapping[str, float], theirs: Mapping[str, float]) -> dict:
    """Two systems on the same inputs: mean difference, permutation p and t interval."""
    if set(ours) != set(theirs):
        raise MeasureError("the systems were not run on the same inputs: "
                           + ", ".join(sorted(set(ours) ^ set(theirs))[:5]))
    diffs = [ours[key] - theirs[key] for key in ours]
    low, high = paired_t_interval(diffs)
    n = len(diffs)
    return {"inputs": n, "ours": sum(ours.values()) / n if n else None,
            "theirs": sum(theirs.values()) / n if n else None,
            "difference": sum(diffs) / n if n else None,
            "p": paired_permutation(diffs), "t_low": low, "t_high": high}


def _all(*checks: Optional[bool]) -> Optional[bool]:
    """False if any check fails; None if one could not be made."""
    if any(check is False for check in checks):
        return False
    return None if any(check is None for check in checks) else True


def _over(value: Optional[float], mark: float) -> Optional[bool]:
    return None if value is None else value > mark


def _at_least(value: Optional[float], mark: float) -> Optional[bool]:
    return None if value is None else value >= mark


def _at_most(value: Optional[float], mark: float) -> Optional[bool]:
    return None if value is None else value <= mark


# -- the measures -------------------------------------------------------------------


def offers_real(by_input) -> dict:
    mark, found = PASS_MARKS["offers_real"], share(by_input)
    return {**found, "passed": _all(_at_least(found["value"], mark["share"]),
                                    _over(found["low"], mark["low"]))}


def hidden_needs(awards: Mapping[str, Mapping]) -> dict:
    """Each award: its country, and whether the removed thing was named by UniLink
    (``found``), by the fixed list of common needs (``fixed_list``), and by UniLink
    with the sentence still in place (``false_alarm``)."""
    def part(rows):
        return {name: share({key: [row[name]] for key, row in rows.items()})
                for name in ("found", "fixed_list", "false_alarm")}

    mark, overall = PASS_MARKS["hidden_needs_found"], part(awards)
    versus = compare({k: float(r["found"]) for k, r in awards.items()},
                     {k: float(r["fixed_list"]) for k, r in awards.items()})
    return {**overall, "versus_fixed_list": versus,
            "countries": {c: part({k: r for k, r in awards.items() if r["country"] == c})
                          for c in (UK, US)},
            "passed": _all(_at_least(overall["found"]["value"], mark["share"]),
                           _over(versus["difference"], 0),
                           _at_most(overall["false_alarm"]["value"], mark["false_alarms"]))}


def gaps_real(gaps: Mapping[str, Mapping[str, Sequence[Mapping]]]) -> dict:
    """``gaps[system][input]`` is the main gaps shown, each rated ``real`` and ``generic``.

    Generic gaps are compared as a share of each input's gaps, over the inputs where both
    systems listed any, so listing fewer gaps is not a way to pass.
    """
    mark = PASS_MARKS["gaps_real"]
    ours, theirs = gaps[UNILINK], gaps[ONE_PROMPT]
    real = share({key: [g["real"] for g in items] for key, items in ours.items()})
    both = [key for key in ours if ours[key] and theirs.get(key)]
    generic = compare(*({key: sum(bool(g["generic"]) for g in rows[key]) / len(rows[key])
                         for key in both} for rows in (ours, theirs)))
    return {**real, "generic": generic,
            "generic_counts": {name: sum(bool(g["generic"]) for items in rows.values()
                                         for g in items)
                               for name, rows in ((UNILINK, ours), (ONE_PROMPT, theirs))},
            "one_prompt_real": share({key: [g["real"] for g in items]
                                      for key, items in theirs.items()}),
            "passed": _all(_at_least(real["value"], mark["share"]), _over(real["low"], mark["low"]),
                           None if generic["difference"] is None else generic["difference"] < 0)}


def _hits(ranks: Mapping[str, Optional[int]], depth: int = SEARCH_DEPTH) -> dict[str, float]:
    return {key: float(rank is not None and rank <= depth) for key, rank in ranks.items()}


def right_paper(ranks: Mapping[str, Mapping[str, Optional[int]]]) -> dict:
    """``ranks[arm][query]`` is the right paper's 1-based place, or None. The full search
    is the reranked arm."""
    hits = {arm: _hits(ranks[arm]) for arm in SEARCH_ARMS}
    arms = {arm: share({q: [bool(h)] for q, h in rows.items()}) for arm, rows in hits.items()}
    keyword, meaning = (compare(hits[RERANKED], hits[arm]) for arm in (KEYWORD, MEANING))
    return {**arms[RERANKED], "arms": arms, "versus_keyword": keyword, "versus_meaning": meaning,
            "passed": _all(_at_least(arms[RERANKED]["value"], PASS_MARKS["right_paper"]["share"]),
                           _over(keyword["difference"], 0), _over(meaning["difference"], 0))}


def reranking(ranks: Mapping[str, Mapping[str, Optional[int]]]) -> dict:
    """The gain from reranking. ``assess`` decides it on the Holm-corrected p."""
    return compare(_hits(ranks[RERANKED]), _hits(ranks[MERGED]))


def judge_against_people(verdicts, repeats, raters, *, epsilon: float = 0.15) -> dict:
    """The matching judge's full/partial/none verdicts beside each rater's."""
    test = alternative_annotator_test(verdicts, raters, epsilon=epsilon)
    both = [key for key in verdicts if key in repeats]
    changed = share({key: [verdicts[key] != repeats[key]] for key in both})
    return {"annotator_test": {"passed": test.passed, "winning_rate": test.winning_rate,
                               "raters": test.raters, "epsilon": epsilon},
            "changed_on_repeat": changed,
            "passed": _all(test.passed, _at_most(changed["value"], PASS_MARKS["judge"]["changed"]))}


def precision_at_3(by_input: Mapping[str, Sequence[bool]]) -> dict[str, float]:
    """Useful teams over three, so an empty place counts as a miss."""
    too_many = [key for key, flags in by_input.items() if len(flags) > SUGGESTIONS]
    if too_many:
        raise MeasureError(f"more than {SUGGESTIONS} suggestions for {', '.join(too_many[:5])}")
    return {key: sum(map(bool, flags)) / SUGGESTIONS for key, flags in by_input.items()}


def suggested_teams(teams: Mapping[str, Mapping[str, Sequence[bool]]]) -> dict:
    """The main test: UniLink against similarity on Precision@3."""
    scores = {name: precision_at_3(rows) for name, rows in teams.items()}
    main = compare(scores[UNILINK], scores[SIMILARITY])
    return {"systems": {name: {"precision_at_3": sum(s.values()) / len(s) if s else None,
                               "of_those_shown": share(teams[name])}
                        for name, s in scores.items()},
            "main": main, "versus_one_prompt": compare(scores[UNILINK], scores[ONE_PROMPT]),
            "passed": None if main["t_low"] is None else
            main["difference"] > 0 and main["p"] < ALPHA and main["t_low"] > 0}


def reasons_supported(by_input) -> dict:
    found = share(by_input)
    return {**found, "passed": _at_least(found["value"], PASS_MARKS["reasons_supported"]["share"])}


def papers_to_build_on(picks: Mapping[str, Iterable[str]],
                       top: Mapping[str, Mapping[str, Sequence[str]]],
                       marks: Mapping[str, Sequence[bool]],
                       rated: Mapping[str, Sequence[bool]]) -> dict:
    """``picks`` are the papers each author named, ``top`` each system's ranking, ``marks``
    whether each "could build on" was an author's pick, and ``rated`` what raters said."""
    def found(system):
        return {q: float(len(set(top[system][q][:PAPER_DEPTH]) & set(chosen)))
                for q, chosen in picks.items()}

    mark = PASS_MARKS["papers_marks"]
    versus = compare(found(UNILINK), found(SIMILARITY))
    benchmark, people = share(marks), share(rated)
    return {"picks_in_top_five": versus, "marks_on_benchmark": benchmark, "marks_by_raters": people,
            "passed": _all(_at_least(versus["difference"], 0),
                           _at_least(benchmark["value"], mark["benchmark"]),
                           _at_least(people["value"], mark["raters"]))}


def access_breaches(breaches: Optional[Sequence]) -> dict:
    return {"count": None if breaches is None else len(breaches), "breaches": list(breaches or ()),
            "passed": None if breaches is None else not breaches}


def speed_and_cost(runs: Sequence[Mapping]) -> dict:
    """Each run's ``gaps_seconds``, ``matches_seconds`` and ``usd``; a run must meet all three."""
    mark = PASS_MARKS["speed_and_cost"]
    limits = ("gaps_seconds", "matches_seconds", "usd")

    def within(names):
        met = sum(all(run[n] <= mark[n] for n in names) for run in runs)
        return met / len(runs) if runs else None

    return {"runs": len(runs), "within_all": within(limits),
            "within": {name: within([name]) for name in limits},
            "passed": _at_least(within(limits), mark["runs"])}


def marker_agreement(model: Mapping[str, bool], people: Mapping[str, Mapping[str, bool]]) -> dict:
    """Two people's check of the model that marks hidden needs. Below 85%, people mark them all."""
    agreed = share({name: [model[key] == value for key, value in marks.items()]
                    for name, marks in people.items()})
    return {**agreed, "model_may_mark": _at_least(agreed["value"], 0.85)}


# -- the whole table ------------------------------------------------------------------


def assess(results: Mapping) -> dict:
    """Every measure whose results are present, then Holm's correction over the secondary tests."""
    measures, tests = {}, {}
    if "offers" in results:
        measures["offers_real"] = offers_real(results["offers"])
    if "hidden" in results:
        measures["hidden_needs_found"] = hidden_needs(results["hidden"])
        tests["hidden needs: UniLink against the fixed list"] = \
            measures["hidden_needs_found"]["versus_fixed_list"]
    if "gaps" in results:
        measures["gaps_real"] = gaps_real(results["gaps"])
        tests["generic gaps: UniLink against one prompt"] = measures["gaps_real"]["generic"]
    if "search" in results:
        measures["right_paper"] = right_paper(results["search"])
        tests["search: UniLink against keyword only"] = measures["right_paper"]["versus_keyword"]
        tests["search: UniLink against meaning only"] = measures["right_paper"]["versus_meaning"]
        measures["reranking"] = reranking(results["search"])
        tests["search: with against without reranking"] = measures["reranking"]
    if "judge" in results:
        measures["judge"] = judge_against_people(**results["judge"])
    if "teams" in results:
        measures["suggested_teams"] = suggested_teams(results["teams"])
        tests["teams: UniLink against one prompt"] = measures["suggested_teams"]["versus_one_prompt"]
    if "reasons" in results:
        measures["reasons_supported"] = reasons_supported(results["reasons"])
    if "papers" in results:
        measures["papers_to_build_on"] = papers_to_build_on(**results["papers"])
        tests["papers: UniLink against similarity"] = \
            measures["papers_to_build_on"]["picks_in_top_five"]
    if "breaches" in results:
        measures["access_breaches"] = access_breaches(results["breaches"])
    if "runs" in results:
        measures["speed_and_cost"] = speed_and_cost(results["runs"])
    corrected = holm({name: t["p"] for name, t in tests.items() if t["p"] is not None})
    secondary = {name: {"difference": tests[name]["difference"], "p": tests[name]["p"],
                        "holm_p": p, "significant": p < ALPHA} for name, p in corrected.items()}
    if "reranking" in measures:
        test = secondary.get("search: with against without reranking")
        measures["reranking"]["passed"] = None if test is None else \
            test["significant"] and test["difference"] > 0
    return {"measures": measures, "secondary_tests": secondary}
