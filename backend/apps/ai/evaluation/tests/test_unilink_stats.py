"""IR-1457: the statistics UniLink's report uses, against worked and published numbers. Pure."""

import pytest

from apps.ai.evaluation import stats


@pytest.mark.parametrize("df, expected", [(1, 12.7062), (4, 2.7764), (10, 2.2281), (44, 2.0154),
                                          (120, 1.9799)])
def test_t_quantiles_match_the_printed_two_sided_five_percent_table(df, expected):
    assert stats.t_quantile(0.975, df) == pytest.approx(expected, abs=5e-5)


def test_t_cdf_with_one_degree_of_freedom_is_the_cauchy_distribution():
    assert stats.t_cdf(1.0, 1) == pytest.approx(0.75)
    assert stats.t_cdf(-1.0, 1) == pytest.approx(0.25)


def test_the_paired_t_interval_on_a_worked_example():
    # 1..5: mean 3, sd sqrt(2.5) = 1.5811, se 0.7071, t(4) = 2.7764, half-width 1.9632.
    low, high = stats.paired_t_interval([1, 2, 3, 4, 5])
    assert (low, high) == pytest.approx((1.0368, 4.9632), abs=1e-4)


def test_one_pair_has_no_interval():
    assert stats.paired_t_interval([0.5]) == (None, None)


def test_holm_on_a_worked_example():
    # Sorted: .005x4 = .02, .01x3 = .03, .03x2 = .06, .04x1 = .04 raised to .06.
    assert stats.holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": 0.005}) == pytest.approx(
        {"a": 0.03, "b": 0.06, "c": 0.06, "d": 0.02})


def test_holm_never_goes_above_one():
    assert stats.holm({"a": 0.6, "b": 0.9}) == {"a": 1.0, "b": 1.0}


def test_benjamini_yekutieli_on_a_worked_example():
    # m = 3, harmonic 11/6: the limits are .00909, .01818 and .02727.
    assert stats.benjamini_yekutieli([0.02, 0.001, 0.017]) == [True, True, True]
    assert stats.benjamini_yekutieli([0.03, 0.001, 0.019]) == [False, True, False]


#: Krippendorff, "Computing Krippendorff's Alpha-Reliability" (2011), example C:
#: four observers, twelve units, missing values. He prints .743 nominal and .815 ordinal.
PUBLISHED = [
    [1, 2, 3, 3, 2, 1, 4, 1, 2, None, None, None],
    [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, None, 3],
    [None, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, None],
    [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, None],
]


def published_units():
    return [[row[u] for row in PUBLISHED if row[u] is not None] for u in range(12)]


def test_krippendorffs_alpha_matches_his_published_nominal_example():
    assert stats.krippendorff_alpha(published_units()) == pytest.approx(0.743, abs=5e-4)


def test_krippendorffs_alpha_matches_his_published_ordinal_example():
    assert stats.krippendorff_alpha(published_units(), order=[1, 2, 3, 4, 5]) == pytest.approx(
        0.815, abs=5e-4)


def test_alpha_is_one_for_perfect_agreement_and_undefined_without_variation():
    assert stats.krippendorff_alpha([["yes", "yes"], ["no", "no"]]) == 1.0
    assert stats.krippendorff_alpha([["yes", "yes"], ["yes", "yes"]]) is None
    assert stats.krippendorff_alpha([]) is None


def labels(text):
    return {str(i): c for i, c in enumerate(text)}


def test_a_judge_that_matches_agreeing_raters_passes_the_alternative_annotator_test():
    raters = {r: labels("yn" * 20) for r in "abc"}
    result = stats.alternative_annotator_test(labels("yn" * 20), raters)
    assert result.passed is True and result.winning_rate == 1.0
    assert result.raters["a"] == {"items": 40, "judge": 1.0, "rater": 1.0, "p": 0.0, "beaten": True}


def test_a_judge_that_always_disagrees_beats_nobody():
    raters = {r: labels("yn" * 20) for r in "abc"}
    result = stats.alternative_annotator_test(labels("ny" * 20), raters)
    assert result.passed is False and result.winning_rate == 0.0
    assert result.raters["b"]["judge"] == 0.0 and result.raters["b"]["rater"] == 1.0


def test_the_annotator_test_p_value_is_the_papers_paired_t_statistic():
    # 40 items; the judge is wrong on 4, so d is 1 four times and 0 otherwise: mean .1,
    # sd .30382, t = (.1 - .15) / (.30382 / sqrt(40)) = -1.0408, p(39 df) = .1522.
    raters = {r: labels("y" * 40) for r in "abc"}
    result = stats.alternative_annotator_test(labels("n" * 4 + "y" * 36), raters)
    assert result.raters["a"]["p"] == pytest.approx(0.1522, abs=5e-4)
    assert result.passed is False


def test_under_thirty_items_the_annotator_test_uses_the_exact_signed_rank_test():
    # Five ties, each -.15 after the penalty: all five negative has probability 1/32.
    raters = {r: labels("yynny") for r in "abc"}
    result = stats.alternative_annotator_test(labels("yynny"), raters)
    assert result.raters["c"]["p"] == pytest.approx(1 / 32)


def test_the_annotator_test_needs_three_raters():
    raters = {r: labels("yynny") for r in "ab"}
    assert stats.alternative_annotator_test(labels("yynny"), raters).passed is None
