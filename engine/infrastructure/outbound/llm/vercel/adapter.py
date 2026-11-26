import json
import time
from typing import Optional

from ai_sdk import generate_text
from shared_logging import get_logger

from engine.application.dtos.outbound.llm import GenericResponse, Request
from engine.application.mappers.outbound.model.provider_answer_mapper import generic_response_of
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.infrastructure.outbound.llm.shared.providers.availability import any_provider_configured
from engine.infrastructure.outbound.llm.shared.providers.config import LLMConfig
from engine.infrastructure.outbound.llm.vercel.messages import build_messages
from engine.infrastructure.outbound.llm.vercel.models import create_model
from engine.infrastructure.outbound.llm.vercel.options import build_options

logger = get_logger(__name__)

NO_USAGE = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}


# Used by: `new_llm()`; the tests also use it.
# Path: composition_root/dependencies/engine/llm_dependencies.py
# Used for: One stateless LLM call per `ask`: the request in, a `GenericResponse` out (the text or the JSON object the model answered, its tokens and the data
# of the call; an answer that is not the JSON the request asked for raises here).
class VercelAIAdapter(LLMOutboundPort):
    """One stateless LLM call per `ask`: the request in, a `GenericResponse` out (the text or the JSON object the model answered, its tokens and the data of the call; an
    answer that is not the JSON the request asked for raises here). The error of a provider is raised as it came, with its `status_code`: the failure rules of the application read it."""

    config: LLMConfig

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    def ask(self, request: Request, tools: Optional[McpToolsPort] = None) -> GenericResponse:
        model = create_model(self.config, request)
        began = time.monotonic()
        try:
            generated = generate_text(
                model=model,
                messages=build_messages(request),
                **build_options(request, tools),
            )
            usage = {**NO_USAGE, **(generated.usage.model_dump() if generated.usage else {})}
            answer = generated.text
            if request.response_format:
                answer = json.loads(generated.text)
            finish_reason = getattr(generated, "finish_reason", None)
            if finish_reason is not None:
                finish_reason = str(finish_reason)
            return generic_response_of(
                answer,
                usage,
                request.model.id,
                request.model.provider,
                round((time.monotonic() - began) * 1000),
                finish_reason,
            )
        except Exception as error:
            logger.exception(
                "Vercel AI SDK error",
                error_type=type(error).__name__,
            )
            raise

    def is_available(self) -> bool:
        """True when at least one provider is configured (a key, or Ollama's URL). No network call."""
        return any_provider_configured(self.config)
