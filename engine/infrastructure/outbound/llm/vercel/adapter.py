import json
from typing import Optional

from ai_sdk import generate_text
from shared_logging import get_logger

from engine.application.dtos.outbound.llm import Request, Response
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.infrastructure.outbound.llm.shared.providers.availability import any_provider_configured
from engine.infrastructure.outbound.llm.shared.providers.config import LLMConfig
from engine.infrastructure.outbound.llm.vercel.messages import build_messages
from engine.infrastructure.outbound.llm.vercel.models import create_model
from engine.infrastructure.outbound.llm.vercel.options import build_options

logger = get_logger(__name__)

NO_USAGE = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}


# Used by: `OutboundAdapters`; the tests also use it.
# Path: composition_root/outbound_adapters.py
# Used for: One stateless LLM call per `ask`: the request in, a domain `Response` out (read with `Response.from_model_json`, so an answer the domain refuses
# raises here and the application retries it as any other failure).
class VercelAIAdapter(LLMOutboundPort):
    """One stateless LLM call per `ask`: the request in, a domain `Response` out (read with `Response.from_model_json`, so an answer the domain refuses raises here and the
    application retries it as any other failure). The error of a provider is raised as it came, with its `status_code`: the failure rules of the application read it."""

    config: LLMConfig

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    def ask(self, request: Request, tools: Optional[McpToolsPort] = None) -> Response:
        model = create_model(self.config, request)
        try:
            generated = generate_text(
                model=model,
                messages=build_messages(request),
                **build_options(request, tools),
            )
            usage = {**NO_USAGE, **(generated.usage.model_dump() if generated.usage else {})}
            if not request.response_format:
                return Response.from_model_json(generated.text, usage)
            return Response.from_model_json(
                json.loads(generated.text),
                usage,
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
