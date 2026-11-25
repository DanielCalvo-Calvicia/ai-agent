"""T-10.5: the record of a call in the metrics of the message."""
from engine.application.dtos.outbound.llm import Message, Request, Role, SelectedModel
from session_runtime.application.runtime.llm.call_recorder import CallRecorder
from session_runtime.application.runtime.metrics.helpers.reported_texts import reported_input_text, reported_output_text
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from tests.application.engine.llm.helpers import FAST, Chain, answer
from session_runtime.domain.base_objects.default_response.response import Response
from tests.application.fakes import ScriptedLLM

MODEL = get_selected_model(FAST)
REQUEST = Request(
    intent=Intent.of("information_request"),
    model=MODEL,
    system_prompt=Message.of(Role.SYSTEM, "rules"),
    message=Message.of(Role.USER, "hello"),
)


def test_the_call_is_recorded_with_the_tokens_the_model_the_step_and_the_texts_the_report_shows():
    chain = Chain(ScriptedLLM())
    CallRecorder(chain.metrics).record(
        answer("said it", 7, 3, 10),
        "triage_specialist",
        1,
        MODEL,
        "a1",
        REQUEST,
        100,
        200,
        55,
    )
    (record,) = chain.metrics.request_log
    assert (
        record.phase_name,
        record.phase_id,
        record.model,
        record.action_id,
        record.duration_ms,
    ) == (
        "triage_specialist",
        1,
        FAST,
        "a1",
        55,
    )
    assert (
        record.prompt_tokens,
        record.completion_tokens,
        record.total_tokens,
    ) == (
        7,
        3,
        10,
    ) and record.cost_usd is not None
    _, _, _, details = chain.reporter.reports[0]
    assert "hello" in details.input_text and details.output_text == "said it" and (
        details.started_ns,
        details.ended_ns,
    ) == (
        100,
        200,
    )


def test_a_response_with_no_token_usage_is_skipped_without_a_word():
    chain = Chain(ScriptedLLM())
    CallRecorder(chain.metrics).record(
        Response(text="x"),
        "s",
        1,
        MODEL,
        None,
        REQUEST,
        0,
        0,
        0,
    )
    assert chain.metrics.request_log == [] and chain.reporter.reports == []
