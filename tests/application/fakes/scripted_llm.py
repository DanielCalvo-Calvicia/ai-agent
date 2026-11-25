from typing import List, Optional, Union

from engine.application.dtos.outbound.llm import GenericResponse, Request
from session_runtime.domain.base_objects.default_response.response import Response
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort


def generic_of(response: Response) -> GenericResponse:
    """The generic response a model would have given for a `Response` a test wrote: the raw object (or, with none, the parts of the schema it has), or its text."""
    if response.text is not None and response.raw is None and not response.to_dict():
        return GenericResponse(
            text=response.text,
            tokens_usage=response.tokens_usage,
        )
    raw = response.raw
    if raw is None:
        raw = response.to_dict()
    return GenericResponse(
        raw=raw,
        tokens_usage=response.tokens_usage,
    )


class ScriptedLLM(LLMOutboundPort):
    """A model that answers from a script: each call takes the next item, a Response or an exception to raise. It remembers every request and the tools
    port it was given, and it never touches the network."""

    script: List[Union[Response, GenericResponse, BaseException]]
    requests: List[Request]
    tools_given: List[Optional[McpToolsPort]]
    available: bool

    def __init__(self, *script: Union[Response, GenericResponse, BaseException], available: bool = True) -> None:
        self.script = list(script)
        self.requests = []
        self.tools_given = []
        self.available = available

    def ask(self, request: Request, tools: Optional[McpToolsPort] = None) -> GenericResponse:
        self.requests.append(request)
        self.tools_given.append(tools)
        if not self.script:
            raise AssertionError("the scripted model was asked more times than it has answers")
        next_answer = self.script.pop(0)
        if isinstance(next_answer, BaseException):
            raise next_answer
        if isinstance(next_answer, Response):
            return generic_of(next_answer)
        return next_answer

    def is_available(self) -> bool:
        return self.available
