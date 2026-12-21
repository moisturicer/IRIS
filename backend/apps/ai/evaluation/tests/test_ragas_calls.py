"""IR-1427: Ragas's vendor calls counted, capped and priced, offline. No database."""

import pytest

pytest.importorskip("ragas")

import httpx2  # noqa: E402

from apps.ai.evaluation import ragas_calls as rc  # noqa: E402
from apps.ai.evaluation.tests.ragas_vendor import BASE_URL, MALFORMED, RecordedVendor  # noqa: E402

ANSWER = "PCFNet flagged 121 protocluster candidates. They span about 17 square degrees. [1]"
PASSAGE = "We find 121 protocluster candidates across 17 deg2 of the HSC-SSP DEEP field."


def _case(n):
    return rc.RagasCase(id=f"F01-{n:02d}", family="F01", user_input="How many candidates?",
                        response=ANSWER, retrieved_contexts=[PASSAGE],
                        reference="PCFNet found 121 protocluster candidates.")


def _grader(vendor, cap, **kwargs):
    meter = rc.CallMeter(vendor.transport(), cap=cap)
    llm = rc.grader(model="google/gemini-test", api_key="test-key", base_url=BASE_URL,
                    meter=meter, **kwargs)
    return llm, meter


class CallCapTests:
    def test_the_cap_stops_a_run_and_nothing_past_it_is_sent(self):
        vendor = RecordedVendor()
        llm, meter = _grader(vendor, cap=3)
        with pytest.raises(rc.CallCapReached):
            rc.score_cases([_case(1), _case(2)], llm, meter, metrics=("faithfulness",))
        assert len(vendor.requests) == 3
        assert meter.sent == 3

    def test_a_run_inside_the_cap_scores_every_case(self):
        vendor = RecordedVendor()
        llm, meter = _grader(vendor, cap=100)
        results = rc.score_cases([_case(1)], llm, meter,
                                 metrics=("faithfulness", "factual_correctness"))
        assert results[0]["scores"] == {"faithfulness": 1.0, "factual_correctness": 1.0}
        assert results[0]["calls"] == {"faithfulness": 2, "factual_correctness": 4}
        assert results[0]["prompt_tokens"]["faithfulness"] > 0
        assert results[0]["completion_tokens"]["factual_correctness"] > 0

    def test_a_vendor_retry_counts_against_the_cap(self):
        vendor = RecordedVendor(faults=[500])
        llm, meter = _grader(vendor, cap=100, sdk_retries=1)
        results = rc.score_cases([_case(1)], llm, meter, metrics=("faithfulness",))
        assert results[0]["calls"] == {"faithfulness": 3}
        assert meter.statuses() == {500: 1, 200: 2}

    def test_a_reply_that_breaks_the_schema_is_asked_again_and_counted(self):
        vendor = RecordedVendor(faults=[MALFORMED])
        llm, meter = _grader(vendor, cap=100, reasks=1)
        results = rc.score_cases([_case(1)], llm, meter, metrics=("faithfulness",))
        assert results[0]["calls"] == {"faithfulness": 3}
        assert results[0]["scores"] == {"faithfulness": 1.0}

    def test_a_request_that_fails_in_transit_still_counts(self):
        vendor = RecordedVendor()

        class Dropped:
            def __init__(self):
                self.first = True

            def handle_request(self, request):
                if self.first:
                    self.first = False
                    # What a real transport raises; openai >= 3.74 retries only httpx2 errors.
                    raise httpx2.ReadError("dropped", request=request)
                return vendor.transport().handle_request(request)

            def close(self):
                pass

        meter = rc.CallMeter(Dropped(), cap=100)
        llm = rc.grader(model="google/gemini-test", api_key="test-key", base_url=BASE_URL,
                        meter=meter, sdk_retries=1)
        results = rc.score_cases([_case(1)], llm, meter, metrics=("faithfulness",))
        assert results[0]["calls"] == {"faithfulness": 3}
        assert meter.sent == 3

    def test_the_default_grader_retries_a_vendor_error(self):
        vendor = RecordedVendor(faults=[500])
        llm, meter = _grader(vendor, cap=100)
        results = rc.score_cases([_case(1)], llm, meter, metrics=("faithfulness",))
        assert results[0]["scores"] == {"faithfulness": 1.0}

    def test_a_spent_key_stops_the_run_without_retrying(self):
        vendor = RecordedVendor(faults=[402] * 10)
        llm, meter = _grader(vendor, cap=100, reasks=3, sdk_retries=2)
        with pytest.raises(rc.KeyLimitReached):
            rc.score_cases([_case(1), _case(2)], llm, meter, metrics=("faithfulness",))
        assert len(vendor.requests) == 1


class TelemetryTests:
    def test_building_a_grader_turns_ragas_usage_telemetry_off(self, monkeypatch):
        from ragas import _analytics

        monkeypatch.setenv("RAGAS_DO_NOT_TRACK", "false")
        _analytics.do_not_track.cache_clear()
        _grader(RecordedVendor(), cap=1)
        assert _analytics.do_not_track() is True


class StructuredOutputTests:
    @pytest.mark.parametrize("mode", rc.MODES)
    def test_every_instructor_mode_round_trips_through_the_chat_completions_wire(self, mode):
        vendor = RecordedVendor()
        llm, meter = _grader(vendor, cap=100, mode=mode)
        results = rc.score_cases([_case(1)], llm, meter, metrics=("faithfulness",))
        assert results[0]["scores"] == {"faithfulness": 1.0}
        assert rc.wire_shape(vendor.requests[0]) == rc.EXPECTED_WIRE[mode]


class MetricErrorTests:
    def test_a_metric_that_fails_is_recorded_and_the_run_goes_on(self):
        vendor = RecordedVendor(faults=[400])
        llm, meter = _grader(vendor, cap=100, reasks=0, sdk_retries=0)
        results = rc.score_cases([_case(1), _case(2)], llm, meter, metrics=("faithfulness",))
        assert "faithfulness" in results[0]["errors"]
        assert "faithfulness" not in results[0]["scores"]
        assert results[1]["scores"] == {"faithfulness": 1.0} and results[1]["errors"] == {}
