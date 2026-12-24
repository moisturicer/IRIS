"""`ThinkTagFilter`: reasoning leaked into the text channel."""

from apps.ai.answers.reasoning import ThinkTagFilter


class NoLeakTests:
    def test_plain_text_with_no_tag_passes_through_unchanged(self):
        f = ThinkTagFilter()
        text, reasoning = f.feed("Rainfall gauges feed the model [1].")
        assert text == "Rainfall gauges feed the model [1]."
        assert reasoning == ""
        assert f.flush() == ("", "")


class SingleChunkLeakTests:
    def test_a_think_block_fully_inside_one_chunk_is_classified_as_reasoning(self):
        f = ThinkTagFilter()
        text, reasoning = f.feed("<think>secret plan</think>Rainfall gauges feed the model.")
        assert text == "Rainfall gauges feed the model."
        assert reasoning == "secret plan"

    def test_text_before_and_after_a_think_block_is_both_kept(self):
        f = ThinkTagFilter()
        text, reasoning = f.feed("Before. <think>hidden</think> After.")
        assert text == "Before.  After."
        assert reasoning == "hidden"

    def test_two_think_blocks_in_one_chunk_are_both_captured(self):
        f = ThinkTagFilter()
        text, reasoning = f.feed("A<think>one</think>B<think>two</think>C")
        assert text == "ABC"
        assert reasoning == "onetwo"


class SplitAcrossChunksTests:
    def test_an_opening_tag_split_across_two_chunks_is_still_recognised(self):
        f = ThinkTagFilter()
        text1, reasoning1 = f.feed("Before <thi")
        text2, reasoning2 = f.feed("nk>secret</think> after")
        assert text1 + text2 == "Before  after"
        assert reasoning1 + reasoning2 == "secret"

    def test_a_closing_tag_split_across_two_chunks_is_still_recognised(self):
        f = ThinkTagFilter()
        text1, reasoning1 = f.feed("<think>secret</thi")
        text2, reasoning2 = f.feed("nk>after")
        assert text1 + text2 == "after"
        assert reasoning1 + reasoning2 == "secret"

    def test_reasoning_split_across_many_small_chunks_reassembles(self):
        f = ThinkTagFilter()
        pieces = ["<th", "ink>", "sec", "ret", "</th", "ink>", "answer"]
        text = ""
        reasoning = ""
        for piece in pieces:
            t, r = f.feed(piece)
            text += t
            reasoning += r
        assert text == "answer"
        assert reasoning == "secret"

    def test_ordinary_text_that_merely_contains_a_lone_angle_bracket_is_not_held_forever(self):
        """Only a genuine prefix of `<think>` or `</think>` is worth withholding."""
        f = ThinkTagFilter()
        text, reasoning = f.feed("5 < 10 and 10 > 5")
        assert text == "5 < 10 and 10 > 5"
        assert reasoning == ""


class UnterminatedTagTests:
    def test_reasoning_still_streams_live_even_if_the_tag_never_closes(self):
        """Text inside `<think>` streams as reasoning without waiting for the close."""
        f = ThinkTagFilter()
        text, reasoning = f.feed("<think>never finishes")
        assert text == ""
        assert reasoning == "never finishes"
        assert f.flush() == ("", "")

    def test_a_trailing_partial_close_tag_resolves_as_reasoning_on_flush(self):
        """A stream ending mid close tag must not leak the fragment into the answer."""
        f = ThinkTagFilter()
        text, reasoning = f.feed("<think>secret</thi")
        assert text == ""
        assert reasoning == "secret"
        flushed_text, flushed_reasoning = f.flush()
        assert flushed_text == ""
        assert flushed_reasoning == "</thi"

    def test_flush_releases_a_false_positive_tag_prefix_as_text(self):
        """A `<` that never becomes `<think>` must not vanish."""
        f = ThinkTagFilter()
        text, reasoning = f.feed("5 is less than 10, written <t")
        assert text == "5 is less than 10, written "
        assert reasoning == ""
        flushed_text, flushed_reasoning = f.flush()
        assert flushed_text == "<t"
        assert flushed_reasoning == ""
