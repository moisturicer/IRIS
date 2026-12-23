"""Which teams are suggested, on small worked examples (IR-1456). No database, no model."""

from itertools import permutations

from apps.ai.unilink.ranking import Rated, choose
from apps.ai.unilink.types import Coverage

FULL, PARTIAL, NONE = Coverage.FULL, Coverage.PARTIAL, Coverage.NONE


def rated(team, need, coverage, critical=False, other_field=False):
    return Rated(team, need, f"{team}-{need}", coverage, critical, other_field)


def teams(*args, **kwargs):
    return [one.team for one in choose(*args, **kwargs)]


def test_the_score_is_one_or_a_half_doubled_when_critical():
    assert [rated("A", "g", c, critical).score for c, critical in (
        (FULL, False), (PARTIAL, False), (FULL, True), (PARTIAL, True), (NONE, True))] == [1, 0.5, 2, 1, 0]


def test_the_team_that_fills_the_most_comes_first():
    # Kites fills two helpful gaps (2), Levels a critical one fully (2) and a helpful one in part (0.5).
    pairs = [rated("Kites", "drone", FULL), rated("Kites", "camera", FULL),
             rated("Levels", "levels", FULL, critical=True), rated("Levels", "drone", PARTIAL)]
    assert teams(pairs) == ["Levels", "Kites"]


def test_the_second_team_is_the_one_that_adds_the_most_to_what_is_open():
    # Twin scores 2 alone but adds nothing after Levels. Camera scores only 0.5 and adds all of it.
    pairs = [rated("Levels", "levels", FULL, critical=True), rated("Twin", "levels", FULL, critical=True),
             rated("Camera", "camera", PARTIAL)]
    assert teams(pairs) == ["Levels", "Camera", "Twin"]


def test_a_need_filled_in_part_is_still_half_open():
    # Both fill the critical need. First is ahead by its extra gap; Second then adds the missing half (1).
    pairs = [rated("First", "levels", PARTIAL, critical=True), rated("First", "maps", FULL),
             rated("First", "camera", FULL), rated("Second", "levels", FULL, critical=True),
             rated("Third", "maps", FULL)]
    assert teams(pairs) == ["First", "Second", "Third"]


def test_three_suggestions_do_not_all_fill_one_need_if_another_can_be_filled():
    crowd = [rated(f"Levels {n}", "levels", FULL, critical=True, other_field=True) for n in range(5)]
    chosen = choose([*crowd, rated("Camera", "camera", PARTIAL)])
    assert {need for one in chosen for need in one.they_offer} == {"levels", "camera"}


def test_teams_for_the_same_need_are_shown_when_it_is_the_only_one():
    assert teams([rated(f"Levels {n}", "levels", FULL) for n in range(5)]) == ["Levels 0", "Levels 1", "Levels 2"]


def test_another_field_wins_a_tie_and_only_a_tie():
    same, other = rated("Same", "levels", FULL), rated("Other", "levels", FULL, other_field=True)
    assert teams([same, other], limit=1) == ["Other"]
    assert teams([same, rated("Other", "levels", PARTIAL, other_field=True)], limit=1) == ["Same"]


def test_helping_each_other_settles_the_next_tie():
    offers = [rated("One way", "levels", FULL), rated("Both ways", "levels", FULL)]
    assert teams(offers, [rated("Both ways", "their maps", FULL)], limit=1) == ["Both ways"]


def test_ties_are_stable():
    pairs = [rated(name, "levels", FULL) for name in "ABC"]
    for order in permutations(pairs):
        assert teams(order) == [pair.team for pair in order]


def test_a_team_that_only_needs_our_offer_is_suggested_after_those_that_fill_a_need():
    offers = [rated("Levels", "levels", PARTIAL), rated("Twin", "levels", PARTIAL)]
    needs = [rated("Wants us", "their need", FULL, critical=True)]
    assert teams(offers, needs) == ["Levels", "Wants us", "Twin"]
    assert teams([], needs) == ["Wants us"]


def test_a_suggestion_keeps_its_best_pair_for_each_need():
    better = Rated("A", "levels", "second offer", FULL)
    [chosen] = choose([Rated("A", "levels", "first offer", PARTIAL), better, rated("A", "maps", PARTIAL)])
    assert chosen.they_offer["levels"] is better and set(chosen.they_offer) == {"levels", "maps"}


def test_nothing_passes():
    assert choose([]) == [] == choose([rated("A", "levels", NONE)], [rated("B", "maps", NONE)])
