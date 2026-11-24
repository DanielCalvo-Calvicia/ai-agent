from typing import List, Optional, Union

from engine.application.dtos.outbound.llm import Request, Response
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort


class ScriptedLLM(LLMOutboundPort):
    """A model that answers from a script: each call takes the next item, a Response or an exception to raise. It remembers every request and the tools
    port it was given, and it never touches the network."""

    script: List[Union[Response, BaseException]]
    requests: List[Request]
    tools_given: List[Optional[McpToolsPort]]
    available: bool

    def __init__(self, *script: Union[Response, BaseException], available: bool = True) -> None:
        self.script = list(script)
        self.requests = []
        self.tools_given = []
        self.available = available

    def ask(self, request: Request, tools: Optional[McpToolsPort] = None) -> Response:
        self.requests.append(request)
        self.tools_given.append(tools)
        if not self.script:
            raise AssertionError("the scripted model was asked more times than it has answers")
        next_answer = self.script.pop(0)
        if isinstance(next_answer, BaseException):
            raise next_answer
        return next_answer

    def is_available(self) -> bool:
        return self.available
