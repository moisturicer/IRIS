"""Building UniLink's test corpus. Every award here is made up."""

import copy

import pytest

from apps.ai.evaluation.unilink_corpus import (
    DEVELOPMENT, FIELDS, SIZES, TEST, UK, US,
    Corpus, CorpusError, Item, Listing, Project, Quota,
    add_volunteer_ideas, build_lock, checksum, choose, clean_text, crossings, halve, hide,
    is_research, lock_problems, merge_listings, propose_needs, split,
)

CLOSING = (
    "This award reflects NSF's statutory mission and has been deemed worthy of support "
    "through evaluation using the Foundation's intellectual merit and broader impacts "
    "review criteria.")


def words(tag, count=130):
    return " ".join(f"{tag}{i}" for i in range(count)) + "."


def listing(key, title="A study of rivers", text=None, **kw):
    return Listing(key=key, title=title, text=text or words(key.replace(":", "")),
                   field=kw.pop("field", "ecology"), country=kw.pop("country", US), **kw)


def test_the_closing_paragraph_and_the_markup_are_removed():
    raw = f"We study rivers &amp; lakes.<br/>\n{CLOSING}"
    assert clean_text(raw) == "We study rivers & lakes."
    assert clean_text(raw.replace("'", "\u2019")) == "We study rivers & lakes."


def test_a_less_than_sign_is_not_markup():
    assert clean_text("keep x < 3 and y > 4") == "keep x < 3 and y > 4"


@pytest.mark.parametrize("title, kind", [
    ("Workshop on River Ecology", ""), ("Conference: Rivers 2023", ""),
    ("Postdoctoral Fellowship in Biology", ""), ("A study of rivers", "Fellowship Award"),
    ("Doctoral Dissertation Research: Rivers", ""),
])
def test_workshops_and_fellowships_are_left_out(title, kind):
    assert not is_research(listing("nsf:1", title, kind=kind))
    assert is_research(listing("nsf:1", kind="Standard Grant"))


def test_the_closing_paragraph_does_not_count_towards_the_length():
    assert not is_research(listing("nsf:1", text=words("a", 100) + " " + CLOSING))


def test_two_listings_of_one_award_become_one():
    shared = words("river")
    merged = merge_listings([
        listing("nsf:2", "Collaborative Research: How rivers move", shared, team=("b",)),
        listing("nsf:1", "Collaborative Research: How rivers move", f"{shared} {CLOSING}", team=("a",)),
        listing("nsf:3", "Something else"),
    ])
    assert [(p.key, p.listings, p.team) for p in merged] == [
        ("nsf:1", ("nsf:1", "nsf:2"), ("a", "b")), ("nsf:3", ("nsf:3",), ())]


def test_listings_with_the_same_text_and_other_titles_become_one():
    shared = words("river")
    merged = merge_listings([listing("nsf:1", "How rivers move", shared),
                             listing("nsf:2", "River movement", shared + " One line more here.")])
    assert len(merged) == 1


def test_the_same_title_with_a_rewritten_summary_is_still_one_award():
    assert len(merge_listings([listing("nsf:1", "RUI: How rivers move"),
                               listing("nsf:2", "Collaborative Research: RUI: How rivers move")])) == 1


def test_choosing_takes_the_same_number_from_every_field_and_says_what_is_short():
    rows = [listing(f"nsf:{name}{i}", field=name) for name in FIELDS for i in range(4)]
    chosen = choose(rows, per_field=3)
    assert [row.field for row in chosen] == [name for name in FIELDS for _ in range(3)]
    assert chosen == choose(rows[::-1], per_field=3)
    with pytest.raises(CorpusError, match="ecology"):
        choose([r for r in rows if r.field != "ecology"], per_field=3)


def filler(n):
    return " ".join(f"Sentence {i} describes how the river carries sand past the old bridge." for i in range(n))


def test_a_hidden_need_leaves_no_mention_behind():
    text = f"{filler(12)} We use satellite imagery. {filler(3)} Satellite-imagery is costly."
    left = hide(text, ("satellite imagery",))
    assert "atellite" not in left and left.count("Sentence") == 15


def test_hiding_is_refused_when_the_need_is_most_of_the_summary():
    with pytest.raises(CorpusError, match="too little"):
        hide(f"{filler(9)} " + "Drones fly over the river every single day of the year. " * 12, ("drones",))
    with pytest.raises(CorpusError, match="never mentions"):
        hide(filler(12), ("drones",))


def test_a_proposed_need_is_hidden_with_its_short_name():
    project = Project("nsf:1", "Rivers", f"{filler(12)} We run density functional theory (DFT) models. "
                      "DFT is slow here.", "ecology", US, (), ("nsf:1",))
    [need] = propose_needs(project)
    assert (need.type, need.terms) == ("method", ("density functional theory", "DFT"))
    assert "DFT" not in hide(project.text, need.terms)


def test_a_thing_the_project_does_not_use_is_not_a_need():
    around = "Modern life runs on lasers and smartphones. " + "The river carries sand to the sea. " * 25
    assert propose_needs(Project("p", "Rivers", around, "ecology", "UK", (), ("p",))) == []
    [need] = propose_needs(Project("p", "Rivers", around + "We will measure depth using lidar.", "ecology", "UK", (), ("p",)))
    assert need.what == "lidar"


def test_a_need_named_in_the_title_is_not_proposed():
    project = Project("nsf:1", "Drones over rivers", f"{filler(12)} We fly drones.",
                      "ecology", US, (), ("nsf:1",))
    assert propose_needs(project) == []


def test_linked_items_stay_on_one_side_even_through_a_third():
    chain = [Item("a", "x", frozenset({"p"}), frozenset({"t"})),
             Item("b", "x", frozenset({"p", "q"}), frozenset({"t"})),
             Item("c", "x", frozenset({"q"}), frozenset({"t"}))]
    others = [Item(str(i), "x", frozenset({f"g{i}"}), frozenset({"t"})) for i in range(3)]
    for seed in range(20):
        placed = split(chain + others, [Quota(TEST, "n", "t", 3), Quota(DEVELOPMENT, "n", "t", 1)],
                       seed=str(seed))
        sides = {side: keys for (side, _), keys in placed.items()}
        assert not crossings(sides, chain + others)
        assert not (set("abc") & set(sides[TEST]) and set("abc") & set(sides[DEVELOPMENT]))


def test_halving_uses_every_item_and_keeps_linked_ones_together():
    items = [Item(f"{team}{i}", "x", frozenset({team})) for team, n in (("a", 3), ("b", 2), ("c", 2)) for i in range(n)]
    left, right = halve(items, 4)
    assert ({k[0] for k in left}, {k[0] for k in right}) == ({"b", "c"}, {"a"})
    with pytest.raises(CorpusError, match="no 1 of 7"):
        halve(items, 1)


def test_a_split_that_cannot_be_filled_apart_is_refused():
    one_team = [Item(str(i), "x", frozenset({"team"}), frozenset({"t"})) for i in range(4)]
    with pytest.raises(CorpusError, match="0 of 1"):
        split(one_team, [Quota(TEST, "n", "t", 1), Quota(DEVELOPMENT, "n", "t", 1)])


def made_up_corpus():
    projects = []
    for country in (UK, US):
        for name in FIELDS:
            for i in range(25):
                key = f"{country.lower()}:{name}{i}"
                # Neighbours share a researcher, so some splits would leak.
                team = (f"{country}{name}{i // 2}",)
                projects.append(Project(key, f"Study {key}", f"{words(key, 60)} {filler(12)} "
                                        "We use survey data.", name, country, team, (key,)))
    papers = [listing(f"plos:{name}{i}", f"Paper {name} {i}", field=name, licence="CC BY")
              for name in FIELDS for i in range(25)]
    return Corpus(projects, papers)


@pytest.fixture(scope="module")
def corpus():
    return made_up_corpus()


@pytest.fixture(scope="module")
def lock(corpus):
    return build_lock(corpus, created="2026-12-24")


def test_the_lock_holds_the_tickets_sizes(lock):
    assert len(lock["projects"]) == 600 and len(lock["papers"]) == 300
    for side in (DEVELOPMENT, TEST):
        rows = lock["inputs"][side]
        for country, prefix in ((UK, "uk:"), (US, "us:")):
            assert sum(k.startswith(prefix) for k in rows["main"]) == SIZES[side]["main"][country]
            assert sum(r["key"].startswith(prefix) for r in rows["hidden"]) == SIZES[side]["hidden"][country]
        assert rows["volunteer"] == {"needed": SIZES[side]["volunteer"], "ideas": []}
    assert len({k.split(":")[1].rstrip("0123456789") for k in lock["inputs"][TEST]["main"]}) == 12


def test_no_input_shares_an_award_or_a_researcher_with_the_development_set(corpus, lock):
    team = {p.key: set(p.team) for p in corpus.projects}
    sides = {side: {k for k in rows["main"]} | {r["key"] for r in rows["hidden"]}
             for side, rows in lock["inputs"].items()}
    assert not sides[TEST] & sides[DEVELOPMENT]
    assert not set().union(*(team[k] for k in sides[TEST])) & set().union(*(team[k] for k in sides[DEVELOPMENT]))


def test_the_lock_holds_no_summary_and_no_researcher(corpus, lock):
    text = str(lock)
    assert "carries sand" not in text and corpus.projects[0].team[0] not in text


def test_every_hidden_need_starts_unchecked(lock):
    assert {row["checked_by"] for side in lock["inputs"].values() for row in side["hidden"]} == {None}


def test_a_good_lock_has_no_problems(corpus, lock):
    assert lock_problems(lock, corpus) == []


def test_an_edited_lock_or_a_changed_text_is_named(corpus, lock):
    edited = copy.deepcopy(lock)
    edited["inputs"][TEST]["main"][0] = edited["inputs"][DEVELOPMENT]["main"][0]
    assert {"the lock was edited after it was written", "an input is used twice"} <= set(lock_problems(edited))

    first = corpus.projects[0]
    changed = Corpus([Project(first.key, first.title, first.text + " New.", first.field, first.country,
                              first.team, first.listings), *corpus.projects[1:]], corpus.papers[1:])
    assert lock_problems(lock, changed) == [
        f"1 projects changed since the lock, e.g. {first.key}",
        f"1 papers are missing, e.g. {corpus.papers[0].key}"]


def test_a_researcher_on_both_sides_is_found_when_the_corpus_is_read_again(corpus, lock):
    a, b = lock["inputs"][TEST]["main"][0], lock["inputs"][DEVELOPMENT]["main"][0]
    relinked = [Project(p.key, p.title, p.text, p.field, p.country, ("same",), p.listings)
                if p.key in (a, b) else p for p in corpus.projects]
    assert lock_problems(lock, Corpus(relinked, corpus.papers)) == ["a source is on both sides"]


def test_volunteer_ideas_are_placed_with_no_volunteer_on_both_sides(lock):
    ideas = [{"key": f"idea:{i}", "volunteer": f"V{i // 2}", "field": "ecology", "title": f"Idea {i}", "text": "made up"}
             for i in range(24)]
    placed = add_volunteer_ideas(lock, ideas)
    who = {row["key"]: row["volunteer"] for row in ideas}
    sides = {side: {who[r["key"]] for r in placed["inputs"][side]["volunteer"]["ideas"]}
             for side in (DEVELOPMENT, TEST)}
    assert [len(placed["inputs"][s]["volunteer"]["ideas"]) for s in (DEVELOPMENT, TEST)] == [5, 15]
    assert not sides[DEVELOPMENT] & sides[TEST]
    assert lock_problems(placed) == [] and placed["digest"] != lock["digest"]
    with pytest.raises(CorpusError, match="already locked"):
        add_volunteer_ideas(placed, ideas)


@pytest.mark.parametrize("said, need", [
    ("expertise in theoretical computer science, and", "theoretical computer science"),
    ("experts in spectroscopy will", "spectroscopy"),
    ("expertise in this area to", None),
    ("expertise in using supercomputers to", None),
])
def test_an_expertise_is_named_whole_or_not_at_all(said, need):
    text = f"{'We study the weather. ' * 40}Our team will use {said} finish the work. {'It rains here. ' * 40}"
    found = [n.what for n in propose_needs(Project("ukri:1", "Rain", text, "ecology", "UK", (), ())) if n.type == "expertise"]
    assert found == ([need] if need else [])


def test_too_few_volunteer_ideas_are_refused(lock):
    with pytest.raises(CorpusError, match="volunteer"):
        add_volunteer_ideas(lock, [{"key": "idea:1", "volunteer": "V1", "field": "ecology", "title": "t", "text": "x"}])


def test_a_volunteer_idea_without_a_field_is_refused(lock):
    with pytest.raises(CorpusError, match="idea:1: `field` must be one of"):
        add_volunteer_ideas(lock, [{"key": "idea:1", "volunteer": "V1", "title": "t", "text": "x"}])


def test_the_checksum_covers_the_title_and_the_text():
    assert checksum("a", "b") != checksum("a", "c") != checksum("d", "c")
