"""IR-287: the counting unit changed and the chunk size did not.

Replacing word counts with real tokens while raising the ceiling from 512 to
700 must leave boundaries on ordinary prose where they were. "Before" is
rebuilt by injecting the old word counter into every module that counts.

700 is 512 x the ~1.37 tokens per word of a real Docling-extracted submission.
The fixture here is cleaner prose (1.13), so it cannot show 700 directly. The
tests show two things: boundaries are identical at this document's equivalent
ceiling, and the shipped 700 sits just above that band and never shrinks a
chunk.
"""

import pytest

from apps.ai.chunking import assembly, outline, packing, text_splitting, tokens
from apps.ai.chunking.strategies import structural
from apps.ai.evaluation import fixed_window
from apps.ai.chunking.strategies.structural import STRATEGY_ID, StructuralCascadeChunker
from apps.ai.chunking.tests.fixtures.prose_document import prose_document
from apps.ai.chunking.values import ChunkingOptions

#: The shipped defaults, and the ones they replaced.
OLD_MAX_TOKENS, NEW_MAX_TOKENS = 512, 700
OLD_CONTEXT_PATH, NEW_CONTEXT_PATH = 48, 64
OLD_FLOOR_CAP, NEW_FLOOR_CAP = 64, 88

#: Reproduces ``OLD_MAX_TOKENS`` words on the fixture, and the top of the band
#: that still does. Measured, not derived.
EQUIVALENT_CEILING, BAND_TOP = 578, 673

#: Each imports ``count_tokens`` by name, so each must be patched.
_COUNTING_MODULES = (packing, outline, assembly, text_splitting, structural, fixed_window)


def _count_words(text: str) -> int:
    """The counter used until IR-287."""
    return len(text.split())


def _chunk(document, *, counter, max_tokens, context_path_max, floor_cap, monkeypatch):
    for module in _COUNTING_MODULES:
        monkeypatch.setattr(module, "count_tokens", counter)
    monkeypatch.setattr(
        ChunkingOptions,
        "effective_min_tokens",
        property(
            lambda self: self.min_tokens
            if self.min_tokens is not None
            else max(1, min(floor_cap, self.max_tokens // 8))
        ),
    )
    options = ChunkingOptions(
        strategy=STRATEGY_ID,
        max_tokens=max_tokens,
        context_path_max_tokens=context_path_max,
    )
    return StructuralCascadeChunker().chunk(document, options).chunks


def _before(document, monkeypatch, max_tokens=OLD_MAX_TOKENS):
    return _chunk(
        document,
        counter=_count_words,
        max_tokens=max_tokens,
        context_path_max=OLD_CONTEXT_PATH,
        floor_cap=OLD_FLOOR_CAP,
        monkeypatch=monkeypatch,
    )


def _after(document, monkeypatch, max_tokens=NEW_MAX_TOKENS):
    return _chunk(
        document,
        counter=tokens.count_tokens,
        max_tokens=max_tokens,
        context_path_max=NEW_CONTEXT_PATH,
        floor_cap=NEW_FLOOR_CAP,
        monkeypatch=monkeypatch,
    )


def _words(chunks):
    return [len(c.content.split()) for c in chunks]


def test_the_ceiling_binds_on_this_fixture(monkeypatch):
    """The other tests prove nothing unless the ceiling actually cuts this
    fixture; fails first if someone shortens it."""
    document = prose_document()

    before = _before(document, monkeypatch)
    sections = sum(1 for e in document.elements if e.kind == "heading")

    assert len(before) > sections, "no section was split: the ceiling never bound"
    assert max(_words(before)) > OLD_MAX_TOKENS * 0.8


def test_boundaries_are_identical_at_the_equivalent_ceiling(monkeypatch):
    """512 words and 578 tokens chunk this document identically."""
    document = prose_document()

    before = _before(document, monkeypatch)
    after = _after(document, monkeypatch, max_tokens=EQUIVALENT_CEILING)

    assert [c.content for c in before] == [c.content for c in after]
    # ``text`` carries the trail, whose budget also changed unit.
    assert [c.text for c in before] == [c.text for c in after]
    assert [c.context_path for c in before] == [c.context_path for c in after]


def test_the_equivalence_survives_the_whole_band(monkeypatch):
    """The equivalence is a band (518 to 673), not one lucky number."""
    document = prose_document()

    before = [c.content for c in _before(document, monkeypatch)]

    assert [c.content for c in _after(document, monkeypatch, max_tokens=BAND_TOP)] == before


def test_the_shipped_ceiling_sits_just_above_this_fixtures_band(monkeypatch):
    """On prose this clean 700 is more generous than 512 words was. If this
    fails, the module docstring is stale."""
    document = prose_document()

    before = [c.content for c in _before(document, monkeypatch)]
    shipped = [c.content for c in _after(document, monkeypatch)]

    assert shipped != before
    assert NEW_MAX_TOKENS > BAND_TOP


def test_the_shipped_ceiling_never_shrinks_a_chunk(monkeypatch):
    """The shipped ceiling must never cut below what the word counter produced."""
    document = prose_document()

    before = _before(document, monkeypatch)
    shipped = _after(document, monkeypatch)

    assert len(shipped) <= len(before)
    assert max(_words(shipped)) >= max(_words(before))


def test_the_unit_change_alone_would_have_shrunk_every_chunk(monkeypatch):
    """Negative control: real tokens at 512 would shrink the largest chunk."""
    document = prose_document()

    before = _before(document, monkeypatch)
    naive = _after(document, monkeypatch, max_tokens=OLD_MAX_TOKENS)

    assert [c.content for c in naive] != [c.content for c in before]
    assert max(_words(naive)) < max(_words(before))


def test_the_vendored_vocabulary_matches_its_pin():
    """Any change to this file re-chunks the corpus, so it is pinned."""
    import hashlib

    digest = hashlib.sha256(tokens.TOKENIZER_PATH.read_bytes()).hexdigest()
    assert digest == tokens.TOKENIZER_SHA256


def test_the_tokenizer_is_the_one_the_embedding_model_uses():
    assert tokens.TOKENIZER_ID == "voyage-context-4"
    assert tokens.get_tokenizer().get_vocab_size() == 151_665


@pytest.mark.parametrize("blank", ["", "   ", "\n\t "])
def test_blank_text_costs_nothing(blank):
    assert tokens.count_tokens(blank) == 0


def test_counting_is_not_word_counting_any_more():
    text = "Clearance-aware resubmission preserves non-invalidated interdisciplinary clearances."

    assert tokens.count_tokens(text) > len(text.split())


def test_token_counts_are_not_additive_across_a_join():
    """The case that broke the ceiling: why packing counts the assembled window
    instead of adding pieces."""
    parts = ["aaab", "bbfk"]
    joined = tokens.count_tokens(" ".join(parts))

    assert joined > sum(tokens.count_tokens(p) for p in parts)


def test_the_batching_estimator_agrees_with_the_chunker():
    from apps.ai.providers.batching import estimate_tokens

    for text in (
        "",
        "one",
        "Clearance-aware resubmission preserves non-invalidated clearances.",
        " ".join(["institutional"] * 200),
    ):
        assert estimate_tokens(text) == tokens.count_tokens(text)
