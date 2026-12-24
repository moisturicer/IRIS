"""Numbering sources in, parsing markers back out. Pure."""

from dataclasses import dataclass

from apps.ai.answers.citations import (
    GroundedAnswer,
    build_prompt,
    parse_citations,
    unresolved_marker_candidates,
)
from apps.ai.retrieval.ports import RetrievedChunk


def chunk(n, content="a passage", page=1, title="A Thesis", path=("A Thesis", "3 Method")):
    return RetrievedChunk(
        chunk_id=100 + n, record_id=n, record_title=title, content=content,
        context_path=path, source_page=page, score=1.0,
    )


@dataclass
class _Turn:
    """Stands in for `Turn`: `build_prompt` reads only `question` and `answer`."""

    question: str
    answer: str = ""


class PromptAssemblyTests:
    def test_sources_are_numbered_from_one_in_order(self):
        prompt = build_prompt("q?", [chunk(1, "alpha"), chunk(2, "beta")])
        assert "[1]" in prompt and "[2]" in prompt
        assert prompt.index("[1]") < prompt.index("[2]")

    def test_the_numbering_is_deterministic(self):
        chunks = [chunk(1, "alpha"), chunk(2, "beta")]
        assert build_prompt("q?", chunks) == build_prompt("q?", chunks)

    def test_the_question_is_present(self):
        assert "weekly pond sampling" in build_prompt("weekly pond sampling", [chunk(1)])

    def test_each_source_carries_its_context_path(self):
        """So the model can tell two identically titled sections apart."""
        prompt = build_prompt("q?", [chunk(1, path=("Thesis", "3 Method", "3.2 Sampling"))])
        assert "Thesis > 3 Method > 3.2 Sampling" in prompt

    def test_a_chunk_with_no_context_path_falls_back_to_its_record_title(self):
        prompt = build_prompt("q?", [chunk(1, title="Tilapia Study", path=())])
        assert "Tilapia Study" in prompt

    def test_no_sources_still_produces_a_usable_prompt(self):
        prompt = build_prompt("q?", [])
        assert "q?" in prompt


class ConversationHistoryInPromptTests:
    """Recent Turns go in verbatim; recalled ones are labelled separately (IR-297)."""

    def test_a_one_off_question_with_no_history_carries_none_of_this(self):
        prompt = build_prompt("q?", [chunk(1)])
        assert "Conversation so far" not in prompt
        assert "Relevant earlier" not in prompt

    def test_recent_turns_appear_verbatim_in_order(self):
        history = [_Turn("first question", "first answer"), _Turn("second question")]
        prompt = build_prompt("q?", [chunk(1)], history=history)
        assert "Conversation so far:" in prompt
        assert "Q: first question" in prompt
        assert "A: first answer" in prompt
        assert "Q: second question" in prompt
        assert prompt.index("first question") < prompt.index("second question")

    def test_a_turn_with_no_answer_yet_shows_no_answer_line(self):
        prompt = build_prompt("q?", [chunk(1)], history=[_Turn("first question")])
        assert "Q: first question" in prompt
        assert "A:" not in prompt

    def test_recalled_turns_are_labelled_separately_from_recent_ones(self):
        prompt = build_prompt(
            "q?",
            [chunk(1)],
            history=[_Turn("recent question", "recent answer")],
            recalled=[_Turn("old fact question", "old fact answer")],
        )
        assert "Conversation so far:" in prompt
        assert "Relevant earlier in this conversation:" in prompt
        assert "Q: old fact question" in prompt
        assert "A: old fact answer" in prompt
        # Verbatim history reads before the recalled section, which reads
        # before the question actually being asked.
        assert (
            prompt.index("recent question")
            < prompt.index("Relevant earlier")
            < prompt.index("old fact question")
            < prompt.index("Question: q?")
        )

    def test_recalled_with_no_recent_history_still_labels_itself(self):
        prompt = build_prompt("q?", [chunk(1)], recalled=[_Turn("old fact question")])
        assert "Relevant earlier in this conversation:" in prompt
        assert "Q: old fact question" in prompt


class CitationParsingTests:
    def test_a_marker_resolves_to_its_chunk_record_and_page(self):
        chunks = [chunk(1, page=7, title="Tilapia Study")]
        _, citations = parse_citations("Yes [1].", chunks)

        assert len(citations) == 1
        assert citations[0].chunk_id == 101
        assert citations[0].record_id == 1
        assert citations[0].record_title == "Tilapia Study"
        assert citations[0].source_page == 7

    def test_several_markers_resolve_in_order(self):
        chunks = [chunk(1), chunk(2), chunk(3)]
        _, citations = parse_citations("First [1], then [3].", chunks)
        assert [c.marker for c in citations] == [1, 3]

    def test_a_repeated_marker_is_one_citation(self):
        """A model citing [1] four times means one source, not four."""
        _, citations = parse_citations("A [1]. B [1]. C [1].", [chunk(1)])
        assert len(citations) == 1

    def test_a_grouped_marker_resolves_to_each_source(self):
        chunks = [chunk(1), chunk(2)]
        _, citations = parse_citations("Both agree [1, 2].", chunks)
        assert [c.marker for c in citations] == [1, 2]

    def test_an_answer_with_no_markers_resolves_nothing(self):
        text, citations = parse_citations("The sources do not cover this.", [chunk(1)])
        assert citations == ()
        assert text == "The sources do not cover this."


class HallucinatedMarkerTests:
    """Models invent [7] when handed four sources, which would read as evidence."""

    def test_a_marker_beyond_the_supplied_sources_is_dropped_from_the_text(self):
        text, citations = parse_citations("Yes [7].", [chunk(1)])
        assert "[7]" not in text
        assert citations == ()

    def test_the_sentence_survives_the_dropped_marker(self):
        text, _ = parse_citations("Sampling was weekly [7].", [chunk(1)])
        assert "Sampling was weekly" in text

    def test_a_valid_marker_beside_an_invalid_one_is_kept(self):
        text, citations = parse_citations("Both [1, 9].", [chunk(1)])
        assert [c.marker for c in citations] == [1]
        assert "[1]" in text and "9" not in text

    def test_zero_is_not_a_valid_marker(self):
        _, citations = parse_citations("Yes [0].", [chunk(1)])
        assert citations == ()

    def test_dropping_a_marker_does_not_leave_a_space_before_the_full_stop(self):
        text, _ = parse_citations("Sampling was weekly [7].", [chunk(1)])
        assert " ." not in text
        assert text.endswith("weekly.")


class NonAsciiMarkerTests:
    """gpt-oss-120b cites with `【1】`, which an ASCII-only pattern silently missed."""

    def test_a_lenticular_marker_resolves(self):
        text, citations = parse_citations("Drying took 3 days【1】.", [chunk(1)])
        assert [c.marker for c in citations] == [1]
        assert "【" not in text and "[1]" in text

    def test_a_fullwidth_marker_resolves(self):
        _, citations = parse_citations("Yes［1］.", [chunk(1)])
        assert [c.marker for c in citations] == [1]

    def test_a_lenticular_marker_out_of_range_is_still_dropped(self):
        text, citations = parse_citations("Yes【7】.", [chunk(1)])
        assert citations == ()
        assert "7" not in text

    def test_mixed_bracket_styles_in_one_answer_both_resolve(self):
        _, citations = parse_citations("A [1] and B【2】.", [chunk(1), chunk(2)])
        assert [c.marker for c in citations] == [1, 2]

    def test_a_mismatched_bracket_pair_is_not_a_citation(self):
        """`[1】` is not a style any model produces."""
        text, citations = parse_citations("Yes [1】.", [chunk(1)])
        assert citations == ()
        assert text == "Yes [1】."


class TrailingSuffixMarkerTests:
    """gpt-oss-120b sometimes appends a suffix: `【1†L1-L5】`. The strings here were
    observed in a live run.
    """

    def test_a_marker_with_a_line_range_suffix_resolves(self):
        text, citations = parse_citations(
            "TAKV spreads traffic across the mesh【1†L1-L5】.", [chunk(1)]
        )
        assert [c.marker for c in citations] == [1]
        assert "【" not in text and "[1]" in text

    def test_several_suffixed_markers_resolve_in_order(self):
        _, citations = parse_citations(
            "MESHKV achieves a 1.35x speed-up【1†L13-L16】 over SHARED【2†L1-L3】.",
            [chunk(1), chunk(2)],
        )
        assert [c.marker for c in citations] == [1, 2]

    def test_the_ascii_bracket_form_with_a_suffix_also_resolves(self):
        """Tolerated on all three bracket styles, though observed only on one."""
        text, citations = parse_citations("Yes [1†L1-L4].", [chunk(1)])
        assert [c.marker for c in citations] == [1]
        assert "[1]" in text

    def test_a_suffixed_marker_out_of_range_is_still_dropped(self):
        text, citations = parse_citations("Yes【7†L1-L2】.", [chunk(1)])
        assert citations == ()
        assert "7" not in text

    def test_existing_plain_markers_are_unaffected(self):
        text, citations = parse_citations("Drying took 3 days【1】.", [chunk(1)])
        assert [c.marker for c in citations] == [1]
        assert "【" not in text and "[1]" in text

    def test_an_unclosed_marker_does_not_eat_the_sentence_after_it(self):
        """With the suffix excluding only closing brackets, an unclosed `【` ran to the next
        close, deleting prose and the genuine second marker.
        """
        text, citations = parse_citations(
            "A【1†L1-L5 and more prose 【2】 end", [chunk(1), chunk(2)]
        )
        assert "and more prose" in text, "the model's words must survive"
        assert [c.marker for c in citations] == [2], "the closed marker resolves"

    def test_a_suffix_cannot_span_a_bracket_of_any_style(self):
        """A suffix stops at any bracket. The `[2]` inside an unclosed marker still
        resolves, and every word is kept.
        """
        text, citations = parse_citations("A【1†see [2]】 end", [chunk(1), chunk(2)])
        assert [c.marker for c in citations] == [2]
        assert "see" in text and "【1†" in text, "nothing is eaten"

    def test_a_suffix_longer_than_the_bound_is_not_a_citation(self):
        """A bounded length stops pathological input consuming unbounded text."""
        _, citations = parse_citations(f"A【1†{'x' * 200}】 end", [chunk(1)])
        assert citations == ()


class GroundedAnswerTests:
    def test_an_answer_with_citations_is_grounded(self):
        answer = GroundedAnswer(text="Yes [1].", citations=(object(),))
        assert answer.is_grounded is True

    def test_an_uncited_answer_is_not_grounded(self):
        """An uncited answer may be right, but a caller must be able to tell."""
        answer = GroundedAnswer(text="The sources do not cover this.", citations=())
        assert answer.is_grounded is False


class UnresolvedMarkerDetectionTests:
    """The loose net that makes the next marker format drift visible; not a resolver."""

    def test_a_resolved_marker_is_not_reported_as_unresolved(self):
        """A resolved marker is rewritten to `[n]`, which the loose pattern matches, so
        overlap must be judged on spans of the raw answer.
        """
        assert unresolved_marker_candidates("Yes [1] and also【2】.") == ()

    def test_a_suffixed_marker_now_supported_is_not_reported(self):
        assert unresolved_marker_candidates("TAKV spreads traffic【1†L1-L5】.") == ()

    def test_an_unsupported_bracket_style_is_reported(self):
        """A future drift: citation-like, and not accepted by `_MARKER`."""
        assert unresolved_marker_candidates("Yes (1) and <2>.") == ("(1)", "<2>")

    def test_a_marker_whose_suffix_exceeds_the_bound_is_reported(self):
        """A suffix over 64 characters is refused, and this makes that loud."""
        answer = f"Yes【1†{'x' * 200}】."
        candidates = unresolved_marker_candidates(answer)
        assert len(candidates) == 1 and candidates[0].startswith("【1†xxx")

    def test_a_mismatched_bracket_pair_is_reported(self):
        assert unresolved_marker_candidates("Yes [1】.") == ("[1】",)

    def test_ordinary_prose_with_numbers_is_not_reported(self):
        """A detector that fires on every year is one nobody reads."""
        prose = "Drying took (3 days) in 2026, at a cost of (2026) pesos, per Table 4."
        assert unresolved_marker_candidates(prose) == ()

    def test_the_leading_digit_limit_is_real(self):
        """A marker not leading with its number is invisible to this."""
        assert unresolved_marker_candidates("Yes [ref:1].") == ()


class PresentationContractTests:
    """Only the presence of the instruction can be asserted, not compliance."""

    def test_it_asks_for_markdown(self):
        from apps.ai.answers.citations import SYSTEM_PROMPT

        assert "Markdown" in SYSTEM_PROMPT

    def test_it_asks_for_mathematics_as_dollar_delimited_latex(self):
        from apps.ai.answers.citations import SYSTEM_PROMPT

        assert "LaTeX" in SYSTEM_PROMPT
        assert "$$" in SYSTEM_PROMPT

    def test_it_forbids_images_links_and_urls(self):
        from apps.ai.answers.citations import SYSTEM_PROMPT

        assert "Never write an image, a link, or a URL" in SYSTEM_PROMPT

    def test_structure_has_thresholds_and_a_ban_on_decoration(self):
        from apps.ai.answers.citations import SYSTEM_PROMPT

        assert "two or more distinct points" in SYSTEM_PROMPT
        assert "three or more things" in SYSTEM_PROMPT
        assert "as decoration" in SYSTEM_PROMPT

    def test_every_grounding_clause_survives_verbatim(self):
        from apps.ai.answers.citations import GROUNDING_RULES, SYSTEM_PROMPT

        assert SYSTEM_PROMPT.startswith(GROUNDING_RULES)
        assert "Answer ONLY from the numbered sources" in SYSTEM_PROMPT
        assert "Never invent a title, author, finding or number" in SYSTEM_PROMPT


class ImageStrippingTests:
    """An image the model composed is removed before it is stored (IR-428)."""

    def test_an_inline_image_is_removed_and_the_sentence_kept(self):
        text, _ = parse_citations(
            "Accuracy rose ![Figure 3](https://x.test/f3.png) after tuning [1].",
            [chunk(1)],
        )
        assert "![" not in text and "x.test" not in text
        assert "Accuracy rose" in text and "after tuning" in text

    def test_a_reference_style_image_is_removed(self):
        text, _ = parse_citations("See ![fig][f3] here.", [chunk(1)])
        assert "![" not in text
        assert "See" in text and "here." in text

    def test_a_citation_marker_is_not_mistaken_for_an_image(self):
        text, citations = parse_citations("It works [1] and again [1][2].", [chunk(1), chunk(2)])
        assert [c.marker for c in citations] == [1, 2]
        assert "[1]" in text and "[2]" in text

    def test_a_marker_next_to_an_image_still_resolves(self):
        text, citations = parse_citations("Shown ![a](u) [1].", [chunk(1)])
        assert [c.marker for c in citations] == [1]
        assert "[1]" in text

    def test_a_plain_link_is_left_alone(self):
        text, _ = parse_citations("See [the docs](https://x.test).", [chunk(1)])
        assert "[the docs](https://x.test)" in text

    def test_only_an_image_the_system_handed_over_survives(self):
        """No image the system did not hand over (ADR-056); nothing hands one over yet."""
        from apps.ai.answers.citations import strip_images

        handed = "/api/v1/records/7/figures/3/"
        answer = f"Shown ![Figure 1]({handed}) and ![Figure 2](https://x.test/f2.png) and ![r][ref]."

        assert strip_images(answer, handed={handed}) == f"Shown ![Figure 1]({handed}) and  and ."
        assert strip_images(answer) == "Shown  and  and ."

    def test_images_in_reports_what_it_found(self):
        from apps.ai.answers.citations import images_in

        assert images_in("a ![x](u) b ![y][r]") == ("![x](u)", "![y][r]")
        assert images_in("no image [1]") == ()


class MathDelimiterTests:
    """The model writes LaTeX delimiters; the renderer reads only `$` and `$$`."""

    def test_inline_parens_become_dollar_math(self):
        text, _ = parse_citations(r"Here \(n_h\) is the imbalance [1].", [chunk(1)])
        assert "$n_h$" in text and r"\(" not in text

    def test_display_brackets_become_double_dollar_math(self):
        text, _ = parse_citations("Defined as\n" + r"\[" + "\nx = y\n" + r"\]" + "\nso [1].", [chunk(1)])
        assert "$$\nx = y\n$$" in text and r"\[" not in text

    def test_dollar_math_is_left_alone(self):
        text, _ = parse_citations("Inline $x_i$ and\n$$\ny\n$$ [1].", [chunk(1)])
        assert "$x_i$" in text and "$$\ny\n$$" in text

    def test_a_citation_marker_is_not_mistaken_for_math(self):
        _, citations = parse_citations("Both [1] and [2].", [chunk(1), chunk(2)])
        assert [c.marker for c in citations] == [1, 2]
