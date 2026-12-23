"""IR-1457: UniLink's measures, each against numbers worked out by hand. Pure.

Every award, team and verdict here is made up.
"""

import pytest

from apps.ai.evaluation import unilink as ul

Y, N = True, False


def test_the_pass_marks_are_the_ones_the_ticket_fixed():
    assert ul.PASS_MARKS == {
        "offers_real": {"share": 0.80, "low": 0.70},
        "hidden_needs_found": {"share": 0.30, "false_alarms": 0.15},
        "gaps_real": {"share": 0.60, "low": 0.50},
        "right_paper": {"share": 0.40},
        "judge": {"changed": 0.10},
        "reasons_supported": {"share": 0.90},
        "papers_marks": {"benchmark": 0.50, "raters": 0.60},
        "speed_and_cost": {"runs": 0.95, "gaps_seconds": 120, "matches_seconds": 240, "usd": 0.60},
    }


def test_a_majority_needs_more_than_half_and_a_tie_is_no_answer():
    assert ul.majority([Y, Y, N]) is Y
    assert ul.majority([Y, N]) is None
    assert ul.majority(["full", "partial", "none"]) is None
    assert ul.majority([]) is None


def test_a_share_counts_items_and_also_averages_within_each_input():
    # 3 of 5 items, but the two inputs' own shares are 1/1 and 2/4.
    found = ul.share({"a": [Y], "b": [Y, Y, N, N], "nothing shown": []})
    assert (found["yes"], found["total"], found["inputs"]) == (3, 5, 2)
    assert found["value"] == pytest.approx(0.6)
    assert found["per_input"] == pytest.approx(0.75)
    assert (found["low"], found["high"]) == pytest.approx((0.2307, 0.8824), abs=1e-4)


def test_offers_need_eighty_percent_and_a_lower_bound_above_seventy():
    # 85/100 has Wilson low .7672; 17/20 is also 85% but its low is .6396.
    assert ul.offers_real({"a": [Y] * 85 + [N] * 15})["passed"] is True
    assert ul.offers_real({"a": [Y] * 17 + [N] * 3})["passed"] is False
    assert ul.offers_real({})["passed"] is None


def award(country, found, fixed, alarm):
    return {"country": country, "found": found, "fixed_list": fixed, "false_alarm": alarm}


def test_hidden_needs_are_reported_for_each_country_and_against_the_fixed_list():
    awards = {"u1": award("UK", Y, N, N), "u2": award("UK", Y, N, N), "u3": award("UK", N, N, N),
              "u4": award("UK", N, Y, N), "s1": award("US", Y, Y, N), "s2": award("US", N, N, N),
              "s3": award("US", N, N, N), "s4": award("US", N, N, Y)}
    result = ul.hidden_needs(awards)
    assert result["found"]["value"] == pytest.approx(3 / 8)
    assert result["countries"]["UK"]["found"]["value"] == pytest.approx(0.5)
    assert result["countries"]["US"]["found"]["value"] == pytest.approx(0.25)
    # Two wins, one loss, five ties: +1/8. All 8 sign flips of three pairs reach |sum| 1, so p = 1.
    assert result["versus_fixed_list"]["difference"] == pytest.approx(1 / 8)
    assert result["versus_fixed_list"]["p"] == 1.0
    assert result["false_alarm"]["value"] == pytest.approx(1 / 8)
    assert result["passed"] is True


def test_hidden_needs_fail_on_too_many_false_alarms_or_no_better_than_the_list():
    noisy = {str(i): award("UK", Y, N, i < 2) for i in range(10)}
    assert ul.hidden_needs(noisy)["passed"] is False
    no_better = {str(i): award("US", Y, Y, N) for i in range(10)}
    assert ul.hidden_needs(no_better)["passed"] is False


def gap(real, generic=N):
    return {"real": real, "generic": generic}


def test_generic_gaps_are_compared_as_shares_within_each_input():
    ours = {"a": [gap(Y), gap(Y, Y)], "b": [gap(Y)], "c": []}
    theirs = {"a": [gap(Y, Y), gap(N, Y)], "b": [gap(Y), gap(Y, Y)], "c": [gap(N, Y)]}
    result = ul.gaps_real({ul.UNILINK: ours, ul.ONE_PROMPT: theirs})
    # a: 1/2 against 2/2, b: 0 against 1/2; c is left out because UniLink listed nothing.
    assert result["generic"]["inputs"] == 2
    assert result["generic"]["difference"] == pytest.approx(-0.5)
    assert result["generic_counts"] == {ul.UNILINK: 1, ul.ONE_PROMPT: 4}
    assert result["value"] == 1.0 and result["one_prompt_real"]["value"] == pytest.approx(3 / 5)
    assert result["passed"] is False  # 3 of 3 has a lower bound of only .4385


def test_real_gaps_pass_with_enough_of_them_and_fewer_generic_ones():
    ours = {str(i): [gap(Y), gap(i % 2 == 0)] for i in range(40)}
    theirs = {str(i): [gap(Y, Y)] for i in range(40)}
    # 60 of 80 is 75%, Wilson low .6452.
    result = ul.gaps_real({ul.UNILINK: ours, ul.ONE_PROMPT: theirs})
    assert result["low"] == pytest.approx(0.6452, abs=1e-4)
    assert result["passed"] is True


def search_ranks():
    return {ul.KEYWORD: {"q1": 1, "q2": None, "q3": 40, "q4": 11},
            ul.MEANING: {"q1": 30, "q2": 10, "q3": None, "q4": 90},
            ul.MERGED: {"q1": 3, "q2": 12, "q3": 20, "q4": 15},
            ul.RERANKED: {"q1": 1, "q2": 10, "q3": 11, "q4": None}}


def test_the_right_paper_counts_down_to_rank_ten_and_no_further():
    result = ul.right_paper(search_ranks())
    assert {arm: r["value"] for arm, r in result["arms"].items()} == {
        ul.KEYWORD: 0.25, ul.MEANING: 0.25, ul.MERGED: 0.25, ul.RERANKED: 0.5}
    assert result["versus_keyword"]["difference"] == pytest.approx(0.25)
    assert result["passed"] is True


def test_reranking_passes_on_the_corrected_p_not_the_raw_one():
    def ranks(hits, n=40):
        return {str(i): 1 if i < hits else None for i in range(n)}
    # Six queries gained and none lost: raw p = 2/2^6 = .03125.
    search = {ul.KEYWORD: ranks(6), ul.MEANING: ranks(6), ul.MERGED: ranks(6), ul.RERANKED: ranks(12)}
    report = ul.assess({"search": search})
    assert report["measures"]["reranking"]["p"] == pytest.approx(0.03125)
    test = report["secondary_tests"]["search: with against without reranking"]
    assert test["holm_p"] == pytest.approx(0.09375)
    assert report["measures"]["reranking"]["passed"] is False


def test_precision_at_three_counts_an_empty_place_as_a_miss():
    assert ul.precision_at_3({"a": [Y, Y, N], "b": [Y], "c": []}) == pytest.approx(
        {"a": 2 / 3, "b": 1 / 3, "c": 0})
    with pytest.raises(ul.MeasureError):
        ul.precision_at_3({"a": [Y] * 4})


def test_the_main_test_on_a_worked_example():
    # Differences in thirds: 1, 1, 1, 1, 1, 1, 0, 2. Sum 8/3, mean 1/3.
    unilink = {str(i): [Y] * n for i, n in enumerate([2, 2, 2, 2, 2, 2, 1, 3])}
    similarity = {str(i): [Y] * 1 for i in range(8)}
    result = ul.suggested_teams({ul.UNILINK: unilink, ul.SIMILARITY: similarity,
                                 ul.ONE_PROMPT: unilink})
    main = result["main"]
    assert main["difference"] == pytest.approx(1 / 3)
    assert main["p"] == pytest.approx(2 / 2 ** 7)  # seven moved pairs, all one way
    # sd of the thirds is .5345, so se .1890 / 3 = .0630 and t(7) = 2.3646 gives +-.1490.
    assert (main["t_low"], main["t_high"]) == pytest.approx((0.1844, 0.4823), abs=1e-4)
    assert result["passed"] is True


def test_the_main_test_fails_when_similarity_wins():
    worse = {str(i): [] for i in range(8)}
    better = {str(i): [Y] for i in range(8)}
    result = ul.suggested_teams({ul.UNILINK: worse, ul.SIMILARITY: better, ul.ONE_PROMPT: worse})
    assert result["main"]["p"] < 0.05 and result["passed"] is False


def test_systems_run_on_different_inputs_are_never_compared():
    with pytest.raises(ul.MeasureError, match="same inputs"):
        ul.compare({"a": 1.0}, {"b": 1.0})


def test_the_judge_needs_both_the_annotator_test_and_steady_verdicts():
    verdicts = {str(i): ul.COVERAGE[i % 3] for i in range(40)}
    raters = {r: dict(verdicts) for r in ("r1", "r2", "r3")}
    assert ul.judge_against_people(verdicts, dict(verdicts), raters)["passed"] is True
    shaky = {k: ul.NONE if int(k) in (1, 2, 4, 5, 7) else v for k, v in verdicts.items()}
    result = ul.judge_against_people(verdicts, shaky, raters)
    assert result["changed_on_repeat"]["value"] == pytest.approx(5 / 40)
    assert result["annotator_test"]["passed"] is True and result["passed"] is False


def test_reasons_need_ninety_percent():
    assert ul.reasons_supported({"a": [Y] * 9 + [N]})["passed"] is True
    assert ul.reasons_supported({"a": [Y] * 8 + [N] * 2})["passed"] is False


def test_papers_to_build_on_count_author_picks_in_the_top_five():
    picks = {"q1": ["p1", "p2"], "q2": ["p9"]}
    top = {ul.UNILINK: {"q1": ["p1", "x", "p2", "y", "z"], "q2": ["a", "b", "c", "d", "e", "p9"]},
           ul.SIMILARITY: {"q1": ["p1", "x", "y", "z", "w"], "q2": ["p9"]}}
    result = ul.papers_to_build_on(picks, top, {"q1": [Y, N]}, {"i1": [Y, Y, N]})
    # UniLink 2 + 0, similarity 1 + 1: equal is enough.
    assert result["picks_in_top_five"]["ours"] == 1.0
    assert result["picks_in_top_five"]["difference"] == 0
    assert result["passed"] is True
    worse = ul.papers_to_build_on(picks, top, {"q1": [Y, N]}, {"i1": [Y, N]})
    assert worse["marks_by_raters"]["value"] == 0.5 and worse["passed"] is False


def test_one_access_breach_fails_and_an_unchecked_run_does_not_pass():
    assert ul.access_breaches([])["passed"] is True
    assert ul.access_breaches(["own project shown"])["passed"] is False
    assert ul.access_breaches(None)["passed"] is None


def test_speed_and_cost_need_all_three_limits_in_the_same_run():
    fine = {"gaps_seconds": 120, "matches_seconds": 240, "usd": 0.60}
    runs = [fine] * 18 + [{**fine, "gaps_seconds": 121}, {**fine, "usd": 0.61}]
    result = ul.speed_and_cost(runs)
    assert result["within"] == {"gaps_seconds": 0.95, "matches_seconds": 1.0, "usd": 0.95}
    assert result["within_all"] == pytest.approx(0.90) and result["passed"] is False
    assert ul.speed_and_cost([fine] * 19 + [runs[-1]])["passed"] is True


def test_people_take_over_marking_below_eighty_five_percent_agreement():
    model = {str(i): Y for i in range(20)}
    close = {"p1": dict(model), "p2": {**model, "0": N, "1": N, "2": N, "3": N}}
    assert ul.marker_agreement(model, close)["value"] == pytest.approx(36 / 40)
    assert ul.marker_agreement(model, close)["model_may_mark"] is True
    apart = {"p1": {k: int(k) > 2 for k in model}, "p2": {k: int(k) > 3 for k in model}}
    assert ul.marker_agreement(model, apart)["model_may_mark"] is False


def test_the_table_holds_only_what_was_measured():
    report = ul.assess({"breaches": [], "runs": []})
    assert set(report["measures"]) == {"access_breaches", "speed_and_cost"}
    assert report["measures"]["speed_and_cost"]["passed"] is None
    assert report["secondary_tests"] == {}
