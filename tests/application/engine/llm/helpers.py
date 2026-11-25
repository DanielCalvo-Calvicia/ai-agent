"""What the tests of `llm_call` build over and over: errors with a status code, responses with tokens, and the whole chain of callers on fakes."""
from engine.application.dtos.outbound.llm import TokensUsage
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.application.runtime.llm.call_recorder import CallRecorder
from session_runtime.application.runtime.model.fallback_caller import FallbackCaller
from session_runtime.application.runtime.model.model_caller import ModelCaller
from session_runtime.application.runtime.llm.recording_model_caller import RecordingModelCaller
from session_runtime.application.runtime.model.retry_wait import RetryWait
from session_runtime.application.runtime.model.retrying_caller import RetryingCaller
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from session_runtime.application.runtime.metrics.helpers.reported_texts import reported_input_text, reported_output_text
from engine.application.services.usage.usage_report import UsageReport
from engine.application.services.settings.agent_settings import AgentSettings
from engine.domain.base_objects.llm._shared.value_objects.known_models import AnthropicModels, GoogleModels
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.domain.base_objects.model_set.value_objects.model_price import ModelPrice
from tests.application.fakes import FakeClock, FakeIds, FakeSettings, RecordingUsageReporter
from tests.application.fakes.model_over import model_over

FAST = GoogleModels.GEMINI_3_1_FLASH_LITE.value
SLOW = GoogleModels.GEMINI_3_6_FLASH.value
THIRD = GoogleModels.GEMINI_3_5_FLASH_LITE.value
CLAUDE = AnthropicModels.CLAUDE_HAIKU_5_5.value


class HttpError(Exception):
    """An error of a provider: it carries the status code the failure rules read."""

    status_code: int

    def __init__(self, status_code, text="provider error"):
        super().__init__(text)
        self.status_code = status_code


class Timeout(Exception):
    pass


def answer(text="ok", prompt=10, completion=5, total=15):
    return Response(
        text=text,
        tokens_usage=TokensUsage(prompt, completion, total),
    )


class Chain:
    """The callers of one message on fakes: the clock, the settings, the metrics and the usage reporter are kept to be read by the test."""

    clock: FakeClock
    settings: FakeSettings
    reporter: RecordingUsageReporter
    metrics: MessageMetrics
    llm: object
    retrying: RetryingCaller
    model_caller: ModelCaller
    caller: RecordingModelCaller

    def __init__(self, llm, settings=None, prices=None, reporter=None):
        self.clock = FakeClock()
        self.settings = settings or FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "1"})
        self.reporter = reporter or RecordingUsageReporter()
        self.metrics = MessageMetrics(
            FakeIds(),
            prices or PriceList({FAST: ModelPrice(1.0, 2.0), SLOW: ModelPrice(3.0, 6.0)}),
            log_llm_call,
            UsageReport(self.reporter),
        )
        self.metrics.begin_message(
            "t",
            "s",
            "the user said",
            profile="p",
            flow="f",
            client="c",
            profile_hash="h" * 64,
        )
        retry_settings = AgentSettings(self.settings)
        self.llm = llm
        self.retrying = RetryingCaller(
            model_over(llm),
            retry_settings,
            RetryWait(retry_settings, self.clock),
        )
        self.model_caller = ModelCaller(
            self.retrying,
            FallbackCaller(model_over(llm)),
            self.clock,
        )
        self.caller = RecordingModelCaller(
            self.model_caller,
            CallRecorder(self.metrics),
        )
