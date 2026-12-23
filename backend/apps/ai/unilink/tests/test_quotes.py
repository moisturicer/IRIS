"""The quote check: code decides whether a quote is really in the text (IR-1455)."""

import pytest

from apps.ai.unilink.quotes import find_quote

FLOOD = (
    "We want to forecast river floods in the city with machine learning. "
    "We will validate the forecast against observed water levels. "
    "The model will run every hour."
)


class QuoteCheckTests:
    def test_a_sentence_copied_word_for_word_is_found(self):
        quote = "We will validate the forecast against observed water levels."
        assert find_quote(quote, FLOOD) == quote

    @pytest.mark.parametrize("quote", [
        "We will validate the forecast against measured water levels.",
        "We already hold ten years of observed water levels.",
        "we will validate the forecast against observed water levels.",
    ])
    def test_a_changed_word_or_an_invented_sentence_is_refused(self, quote):
        assert find_quote(quote, FLOOD) is None

    @pytest.mark.parametrize("quote", [
        "We want to forecast river floods in the city with machine learning. The model will run every hour.",
        "We want to forecast river floods ... against observed water levels.",
    ])
    def test_two_separate_sentences_joined_into_one_quote_are_refused(self, quote):
        assert find_quote(quote, FLOOD) is None

    def test_line_breaks_and_spacing_do_not_matter_on_either_side(self):
        broken = "We will validate the\nforecast  against\r\n\tobserved\u00a0water levels."
        clean = "We will validate the forecast against observed water levels."
        assert find_quote(clean, broken) == clean
        assert find_quote(broken, FLOOD) == clean

    @pytest.mark.parametrize("quote", ["We need water", "e will validate the forecast"])
    def test_a_quote_may_not_start_or_stop_inside_a_word(self, quote):
        assert find_quote(quote, "We need waterproof sensors. We will validate the forecast.") is None

    @pytest.mark.parametrize("quote", ["", "  \n", "water levels", None, 7, ["We"]])
    def test_what_is_too_short_to_show_anything_or_is_not_text_is_refused(self, quote):
        assert find_quote(quote, FLOOD) is None

    def test_a_quote_may_come_from_the_title_but_not_run_across_into_the_abstract(self):
        title = "Forecasting city river floods"
        assert find_quote("Forecasting city river floods", title, FLOOD) == title
        assert find_quote("river floods We want to forecast", title, FLOOD) is None

    def test_a_later_whole_word_match_counts_when_an_earlier_one_is_inside_a_word(self):
        text = "We need waterproof sensors. We need water every day."
        assert find_quote("We need water", text) == "We need water"

    def test_a_citation_number_stuck_to_the_full_stop_does_not_hide_the_sentence(self):
        text = "Floods follow high water levels.3 We measure them."
        assert find_quote("Floods follow high water levels.", text) == "Floods follow high water levels."
