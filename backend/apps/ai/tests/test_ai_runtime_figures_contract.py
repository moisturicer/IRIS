"""Looking at a paper's Figures under agent-research-17 (IR-1440, ADR-049).

The executor's half, with a recording model and Figures held in memory: what is
sent, withheld, checked and delivered, never how a real model reads a chart.
Django's half is `test_runtime_figures.py`; both together, `test_ai_runtime_figures_db.py`.
"""

import dataclasses
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from ai.agent import assurance, checkpoint, pictured  # noqa: E402
from ai.agent.context import measure  # noqa: E402
from ai.agent.dialect import ChatCompletions  # noqa: E402
from ai.agent.executor import AgentExecutor  # noqa: E402
from ai.agent.prompts import FIGURES_INSTRUCTIONS, LATEX_INSTRUCTIONS, PROMPTS  # noqa: E402
from ai.agent.protocol import AgentRequest, ModelTurn, StopReason, ToolCall, ToolGroup, ToolResult, User  # noqa: E402
from ai.agent.tools import Investigation, ManuscriptRead, SeenFigure  # noqa: E402
from ai.domain.figures import Image  # noqa: E402
from ai.infrastructure.recording_adapter import RecordingAgentProvider  # noqa: E402
from ai.research.figures import FiguresUnreachable  # noqa: E402
from ai.research.tools import (  # noqa: E402
    NO_FIGURE, OK, Coverage, FigureRef, Reading, ToolResult as Evidence,
)
from ai.runs.executor import Citation, PriorTurn, Unavailable  # noqa: E402
from ai.runs.store import shown_facts  # noqa: E402
from .test_ai_runtime_agent_loop_contract import (  # noqa: E402
    MILLION, PIN, PROFILES, call, context, handle, recording, reply, run, tools,
)
from .test_ai_runtime_context_contract import RESERVES  # noqa: E402
from .test_ai_runtime_recent_contract import Dated  # noqa: E402

PIN_16 = dataclasses.replace(PIN, prompt_version="agent-research-16", tool_version="research-14")
PIN_17 = dataclasses.replace(PIN, prompt_version="agent-research-17", tool_version="research-15")
CITE = f"[{handle('P', 1)}]"
DATA = "QUJD" * 100
CAPTION = "Figure 3. Accuracy by epoch"
MARKED = "Read from Figure 3, accuracy is approximately 85%."
GONE = "stopped being available"
NO_ROOM = "no room left"


class Pictured(Dated):
    """Paper 1 has five Figures: 3 on page 7 has a caption, the rest have none."""

    def __init__(self):
        super().__init__()
        self.captions = {31: (7, CAPTION), 32: (9, ""), 33: (10, ""), 34: (11, ""), 35: (12, "")}
        self.data = DATA
        self.withdrawn = set()
        self.down = False
        self.checks = 0
        self.reopened = []

    def source(self):
        return self.papers[1][1]

    async def list_figures(self, paper):
        self.calls.append(("list_figures", paper))
        self._up()
        refs = tuple(FigureRef(i, page, caption, self.source()) for i, (page, caption) in self.captions.items())
        return Evidence(OK, figures=refs, dependencies=frozenset({self.source()}), coverage=Coverage(len(refs), len(refs)))

    async def view_figure(self, paper, figure_id):
        self.calls.append(("view_figure", figure_id))
        self._up()
        if not callable(self.withdrawn) and figure_id in self.withdrawn:
            return Evidence.unavailable(NO_FIGURE)
        page, caption = self.captions[figure_id]
        return Evidence(OK, figures=(FigureRef(figure_id, page, caption, self.source()),),
                        image=self.image(figure_id), dependencies=frozenset({self.source()}), coverage=Coverage(1, 1))

    def image(self, figure_id):
        return Image(1, figure_id, "image/jpeg", 800, 600, self.data)

    def _up(self):
        if self.down:
            raise FiguresUnreachable("ConnectError")

    async def figures_current(self, wanted):
        self.checks += 1
        if callable(self.withdrawn):
            return frozenset(w for w in wanted if w[1] not in self.withdrawn(self.checks))
        self._up()
        return frozenset(w for w in wanted if w[1] not in self.withdrawn)

    async def reopen_figure(self, record_id, figure_id):
        self.reopened.append((record_id, figure_id))
        return None if figure_id in self.withdrawn else self.image(figure_id)

    async def reauthorize(self, handles, counted, turns=()):
        return None


def seen(figure_id=31, page=7, caption=CAPTION):
    return SeenFigure("F" + f"{figure_id:020x}", 1, figure_id, page, caption, "11:e1")


def fig(corpus, figure_id=31):
    from ai.agent.tools import _figure_handle
    page, caption = corpus.captions[figure_id]
    return _figure_handle(1, FigureRef(figure_id, page, caption, corpus.source()))


FOUND = tools(call("a", "search", query="floods"))
LISTED = tools(call("b", "list_figures", paper=handle("R", 1)))


def view(corpus, *figures, name="v"):
    return tools(*(call(f"{name}{n}", "view_figure", figure=fig(corpus, f)) for n, f in enumerate(figures)))


def ask(corpus, *responses, pin=PIN_17, question="What does Figure 3 show?", ctx=None, provider=None):
    provider = provider or recording(*responses)
    result = run(AgentExecutor(provider, pin, RESERVES, profiles=PROFILES).answer(question, corpus, ctx or context()))
    return provider.requests, result


def looked(corpus, *drafts, **kw):
    return ask(corpus, FOUND, LISTED, view(corpus, 31), *(reply(d) for d in drafts), **kw)


def content(payload, call_id):
    return next(m for m in payload["messages"] if m.get("tool_call_id") == call_id)["content"]


def pictures(payload):
    return [part for m in payload["messages"] if isinstance(m["content"], list) for part in m["content"]
            if part["type"] == "image_url"]


# --- The pin ------------------------------------------------------------------------

def test_agent_research_17_adds_one_paragraph_and_two_tools_and_16_keeps_its_own():
    assert PROMPTS[("agent-research-17", "research-15")] is FIGURES_INSTRUCTIONS
    added = FIGURES_INSTRUCTIONS[FIGURES_INSTRUCTIONS.index("Figures. Reading"):
                                 FIGURES_INSTRUCTIONS.index("Papers. When the reader names")]
    assert FIGURES_INSTRUCTIONS.replace(added, "").replace(
        "that you did not look at a figure you did not open,", "that figures were not interpreted,"
    ) == LATEX_INSTRUCTIONS
    assert not any("view_figure" in text for pin, text in PROMPTS.items() if pin[1] not in ("research-15", "research-16"))
    offered = {}
    for pin in (PIN_16, PIN_17):
        requests, _ = ask(Pictured(), reply("General background."), pin=pin)
        offered[pin.tool_version] = [t["function"]["name"] for t in requests[0]["tools"]]
    assert set(offered["research-15"]) - set(offered["research-14"]) == {"list_figures", "view_figure"}
    assert [n for n in offered["research-15"] if n not in ("list_figures", "view_figure")] == offered["research-14"]


# --- Looking at a Figure --------------------------------------------------------------

def test_the_model_is_sent_the_image_with_its_page_and_printed_caption():
    corpus = Pictured()
    requests, result = looked(corpus, f"{MARKED} It predicted 87 floods {CITE}.")
    listed = json.loads(content(requests[2], "b"))
    assert listed["figures"][0] == {"figure": fig(corpus), "page": 7,
                                    "caption": f"<paper_text>{CAPTION}</paper_text>"}
    assert listed["figures"][1]["caption"] is None and listed["can_open"] == 3
    text, image = content(requests[3], "v0")
    shown = json.loads(text["text"])
    assert (shown["image"], shown["page"], shown["can_open"]) == ("attached", 7, 2)
    assert image == {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{DATA}"}}
    assert result.answer == f"{MARKED} It predicted 87 floods [1]."
    assert corpus.source() in result.sources


def test_a_fourth_image_is_refused_and_the_run_goes_on():
    corpus = Pictured()
    requests, result = ask(corpus, FOUND, LISTED, view(corpus, 31, 32, 33, 34), reply(MARKED))
    assert len(pictures(requests[-1])) == 3
    assert json.loads(content(requests[-1], "v3"))["reason"] == "figure_limit"
    assert result.answer == MARKED


def test_a_missing_a_refused_and_an_unlisted_figure_read_the_same_and_end_nothing():
    corpus = Pictured()
    corpus.withdrawn = {32}
    unlisted = tools(call("w", "view_figure", figure="F" + "0" * 20), call("x", "view_figure", figure=fig(corpus, 32)))
    requests, result = ask(corpus, FOUND, LISTED, unlisted, reply("I could not look at that figure."))
    assert content(requests[-1], "w") == content(requests[-1], "x")
    assert json.loads(content(requests[-1], "w")) == {"status": "unavailable", "reason": NO_FIGURE}
    assert result.answer == "I could not look at that figure."


def test_an_outage_while_opening_a_figure_is_said_and_ends_nothing():
    corpus = Pictured()
    corpus.down = True
    requests, result = ask(corpus, FOUND, LISTED, reply(f"It predicted 87 floods {CITE}."))
    assert json.loads(content(requests[-1], "b"))["reason"] == "tool_unavailable"
    assert result.answer.startswith("It predicted 87 floods [1].")
    assert "listing a paper's figures" in result.answer


# --- Room and price ------------------------------------------------------------------

def test_an_image_counts_as_visual_tokens_but_with_all_its_bytes():
    def measured(image):
        history = (User("q"), ModelTurn((ToolGroup((ToolCall("c", "view_figure"),)),), StopReason.TOOLS),
                   ToolResult("c", "{}", image=image))
        return measure(AgentRequest(PIN_17, "i", history, max_output_tokens=10), ChatCompletions(), MILLION, RESERVES)

    without, small, heavy = measured(None), measured(Image(1, 31, "image/jpeg", 800, 600, DATA)), measured(
        Image(1, 31, "image/jpeg", 800, 600, DATA * 100))
    assert small.occupancy_tokens == heavy.occupancy_tokens
    assert 638 <= small.occupancy_tokens - without.occupancy_tokens < 638 + 200
    assert heavy.request_bytes - small.request_bytes == len(DATA) * 99


def test_an_image_that_does_not_fit_is_withheld_and_the_answer_says_so():
    corpus = Pictured()
    corpus.data = "QUJD" * 50_000
    tight = dataclasses.replace(MILLION, max_request_bytes=100_000)
    provider = RecordingAgentProvider(
        responses=[FOUND, LISTED, view(corpus, 31), reply(MARKED), reply("There was no room for it.")],
        capabilities=("continuation",), capacities={"scripted-model": tight})
    requests, result = ask(corpus, provider=provider)
    assert json.loads(content(requests[-1], "v0")) == {"withheld": "exceeds_context", "coverage": "none"}
    # It was never seen, so nothing may be read from it.
    assert "85" in requests[-1]["messages"][-1]["content"]
    assert result.answer.startswith("There was no room for it.") and NO_ROOM in result.answer


# --- Access withdrawn ------------------------------------------------------------------

def test_a_figure_withdrawn_after_it_was_opened_is_never_sent():
    corpus = Pictured()
    corpus.withdrawn = lambda check: {31}
    requests, result = looked(corpus, "I could not look at it.")
    assert not any(pictures(r) for r in requests)
    assert json.loads(content(requests[-1], "v0")) == {"status": "unavailable", "reason": NO_FIGURE}
    assert result.answer.startswith("I could not look at it.") and GONE in result.answer


def test_a_withdrawn_figure_stays_out_when_access_returns():
    corpus = Pictured()
    corpus.withdrawn = lambda check: {31} if check == 1 else set()
    requests, _ = looked(corpus, MARKED, "I could not look at it.")
    assert len(requests) == 5 and not any(pictures(r) for r in requests)


def test_a_value_read_from_a_figure_withdrawn_before_delivery_fences_the_answer():
    corpus = Pictured()
    corpus.withdrawn = lambda check: set() if check == 1 else {31}
    with pytest.raises(Unavailable) as refused:
        looked(corpus, MARKED)
    assert refused.value.code == "source_changed"


def test_an_answer_that_reads_nothing_from_a_withdrawn_figure_is_delivered_and_says_so():
    corpus = Pictured()
    corpus.withdrawn = lambda check: set() if check == 1 else {31}
    _, result = looked(corpus, f"It predicted 87 floods {CITE}.")
    assert result.answer.startswith("It predicted 87 floods [1].") and GONE in result.answer


def test_when_django_cannot_be_asked_the_image_is_not_sent():
    corpus = Pictured()

    async def unreachable(wanted):
        raise FiguresUnreachable("ConnectError")

    corpus.figures_current = unreachable
    requests, result = looked(corpus, "I could not look at it.")
    assert not any(pictures(r) for r in requests) and GONE in result.answer


# --- Values read off a Figure ------------------------------------------------------------

@pytest.mark.parametrize("draft", [
    MARKED, "Read from Fig. 3, accuracy is about 85%.", "As read from Figure 3(a), accuracy is around $85\\%$.",
    "Read from Figure 3, accuracy is $\\approx 85\\%$.", "Reading from the figure on page 7, it is roughly 85%."])
def test_a_marked_value_from_an_opened_figure_is_delivered_unrepaired(draft):
    requests, result = looked(Pictured(), draft)
    assert len(requests) == 4
    assert result.answer == draft.replace("Fig. 3", "Figure 3")


@pytest.mark.parametrize("draft", [
    "Accuracy is 85%.", "Accuracy is approximately 85%.", "Read from Figure 3, accuracy is 85%.",
    "Figure 3 shows about 85%.", "Read from Figure 4, accuracy is approximately 85%.",
    "Read from Figure 3, which is about the model, accuracy is 85%.", f"{MARKED} It then reaches 91%."])
def test_an_unmarked_value_still_fails_and_the_repair_says_how_to_mark_it(draft):
    requests, result = looked(Pictured(), draft, MARKED)
    assert len(requests) == 5
    assert "Read from Figure 3, accuracy is approximately 85%." in requests[-1]["messages"][-1]["content"]
    assert result.answer == MARKED


def test_an_earlier_pins_repair_never_mentions_figures():
    requests, _ = ask(Pictured(), FOUND, reply("Accuracy is 85%."), reply(f"It predicted 87 floods {CITE}."), pin=PIN_16)
    assert "figure you opened" not in requests[-1]["messages"][-1]["content"]


def test_a_figure_only_listed_supports_no_value():
    requests, _ = ask(Pictured(), FOUND, LISTED, reply(MARKED), reply("I did not open it."))
    assert len(requests) == 4


def prior(answer):
    return context(prior=(PriorTurn("What does Figure 3 show?", answer, "answer", 1),))


def test_a_value_an_earlier_answer_read_off_a_figure_never_becomes_a_fact():
    found = {}
    for draft in ("Accuracy was 85%.", MARKED, "Read from Figure 3, accuracy is approximately 91%.",
                  "Read from Figure 9, accuracy is approximately 85%."):
        investigation = Investigation(None, visual=True)
        investigation.searched = True
        investigation.papers[1] = (handle("R", 1), "Flood forecasting")
        found[draft] = assurance.findings(draft, investigation, prior=prior(f"{MARKED} It ran 12 epochs [1].").prior)
    assert found == {
        "Accuracy was 85%.": {"unsupported_number": ["85"]}, MARKED: {},
        "Read from Figure 3, accuracy is approximately 91%.": {"unsupported_number": ["91"]},
        "Read from Figure 9, accuracy is approximately 85%.": {"unsupported_number": ["9", "85"]}}


def test_a_value_marked_as_not_established_earlier_is_not_a_fact_either():
    plain, read = assurance._earlier_values([f"Accuracy is 85% {assurance.QUALIFIER}. It ran 12 epochs [1]."])
    assert not read and {int(n) for n in plain} == {12, 1}


@pytest.mark.parametrize("caption, label", [
    ("Figure 3. Accuracy", "3"), ("Fig. 4.2: Loss", "4.2"), ("FIGURE A1 Setup", "a1"), ("Accuracy by epoch", None),
    ("", None)])
def test_a_printed_caption_gives_the_figure_its_number(caption, label):
    assert pictured.label(caption) == label


# --- What a Turn says it looked at ---------------------------------------------------------

@pytest.mark.parametrize("opened, expected", [(False, False), (True, True)])
def test_visual_interpretation_is_true_only_when_an_image_was_opened(opened, expected):
    investigation = Investigation(None, visual=True)
    investigation.listed["F1"] = seen()
    investigation.readings["11:e1"] = ManuscriptRead(1, "Flood forecasting", Reading(
        passages=3, covered=None, missing=(), pages=9, pages_no_passage_starts_on=(), formulas=0, captions=1,
        overlap_chars=0, continue_after=None, title="Flood forecasting"))
    if opened:
        investigation.opened["F1"] = seen()
    [fact] = assurance.reading_coverage((Citation(1, "q", 4, "11:e1"),), investigation)
    assert fact["visual_interpretation"] is expected
    assert shown_facts([fact])[0]["visual_interpretation"] is expected


# --- A worker that takes the run over -----------------------------------------------------

def interrupted(corpus):
    """The checkpoint a worker left after it opened Figure 3."""
    saved = []

    async def save(step, body):
        saved.append((step, body))
        return True

    looked(corpus, MARKED, ctx=dataclasses.replace(context(), save=save))
    step, body = saved[-1]
    return {"step": step, "body": body}


def test_a_checkpoint_keeps_which_figure_was_opened_and_never_its_image():
    saved = interrupted(Pictured())
    assert DATA not in json.dumps(saved) and "base64" not in json.dumps(saved)
    [entry] = [e for e in saved["body"]["history"] if e.get("image")]
    assert entry["image"] == {"record_id": 1, "figure_id": 31, "media_type": "image/jpeg", "width": 800, "height": 600}
    restored = checkpoint.load(json.loads(json.dumps(saved["body"])), pin=PIN_17, bounds=PROFILES["ordinary"],
                               task=saved["body"]["task"])
    found = Investigation(None, visual=True)
    restored.apply(found)
    assert [s.figure_id for s in found.opened.values()] == [31] and found.images_sent == 1


def test_a_replacement_worker_asks_for_the_image_again():
    saved, corpus = interrupted(Pictured()), Pictured()
    requests, result = ask(corpus, reply(MARKED), ctx=context(checkpoint=saved))
    assert corpus.reopened == [(1, 31)]
    assert len(pictures(requests[0])) == 1 and result.answer == MARKED


def test_a_replacement_worker_refused_the_image_goes_on_without_it():
    saved, corpus = interrupted(Pictured()), Pictured()
    corpus.withdrawn = {31}
    requests, result = ask(corpus, reply(MARKED), reply("I could not look at it."), ctx=context(checkpoint=saved))
    assert not any(pictures(r) for r in requests)
    assert result.answer.startswith("I could not look at it.") and GONE in result.answer
