"""IR-1432: ADR-079 §10's paired permutation test and bootstrap interval. Pure."""

import pytest

from apps.ai.evaluation import stats


def test_no_difference_at_all_gives_p_one():
    assert stats.paired_permutation([0, 0, 0, 0]) == 1.0


def test_ten_wins_and_no_losses_is_the_exact_two_sided_sign_test():
    # Of 2^10 sign assignments only all-plus and all-minus are as extreme.
    assert stats.paired_permutation([1] * 10) == pytest.approx(2 / 1024)


def test_ties_do_not_change_the_test():
    # Five wins among twenty ties: 2 / 2^5, not significant.
    assert stats.paired_permutation([1] * 5 + [0] * 20) == pytest.approx(0.0625)


def test_a_large_sample_is_sampled_reproducibly_and_still_finds_a_clear_win():
    diffs = [1] * 30 + [-1] * 2 + [0] * 40
    p = stats.paired_permutation(diffs, iterations=2000, seed=7)
    assert p == stats.paired_permutation(diffs, iterations=2000, seed=7)
    assert p < 0.01


def test_an_empty_comparison_has_no_p_value_or_interval():
    assert stats.paired_permutation([]) is None
    assert stats.bootstrap_ci([]) == (None, None)


def test_a_constant_difference_has_a_degenerate_interval_at_that_value():
    assert stats.bootstrap_ci([0.5] * 12) == (0.5, 0.5)


def test_a_balanced_sample_straddles_zero_and_a_lopsided_one_excludes_it():
    low, high = stats.bootstrap_ci([1, -1] * 20, iterations=2000, seed=3)
    assert low < 0 < high
    low, high = stats.bootstrap_ci([1] * 30 + [0] * 10, iterations=2000, seed=3)
    assert 0 < low <= 0.75 <= high <= 1
