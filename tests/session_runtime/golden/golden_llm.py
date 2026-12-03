import hashlib
import json
import re
from typing import Any, Callable, Dict, List, Optional

from engine.application.dtos.outbound.llm import GenericResponse, Request, TokensUsage
from engine.application.mappers.outbound.model.provider_answer_mapper import generic_response_of
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort

USAGE = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
ACTION_ID = re.compile(r'"id": "([^"]+)"')
NEXT = {
    "ready_to_execute": True,
    "status": "proceed",
    "recommended_action": "",
    "blocking_reason": "",
    "requested_user_input": [],
}


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class GoldenLLM(LLMOutboundPort):
    """The scripted model of the golden test (the old `ScriptedLLM` of `test_flow_golden.py`): it answers by the NAME of the response format, with a canned answer that a scenario may
    replace (`overrides`: a dictionary, or a function of the request), and it records every request it gets: the format, the model, the system prompt (its hash and length), the
    message, the hash of the schema, the sampling, the intent and the tools."""

    overrides: Dict[str, Any]
    calls: List[Dict[str, Any]]

    def __init__(self, overrides: Optional[Dict[str, Any]] = None) -> None:
        self.overrides = overrides or {}
        self.calls: List[Dict[str, Any]] = []

    def is_available(self) -> bool:
        return True

    def ask(self, request: Request, tools: Optional[McpToolsPort] = None) -> GenericResponse:
        name = "<text>"
        if request.response_format:
            name = request.response_format.name.value
        self.calls.append(self.record(request, name))
        if name == "<text>":
            return GenericResponse(
                text="Please tell me the missing details.",
                tokens_usage=TokensUsage(10, 5, 15),
            )
        canned_answer = self.overrides.get(name)
        if callable(canned_answer):
            canned_answer = canned_answer(request)
        if canned_answer is None:
            canned_answer = self.default(name, request)
        return generic_response_of(
            canned_answer,
            USAGE,
            request.model.id,
            request.model.provider,
        )

    @staticmethod
    def record(request: Request, name: str) -> Dict[str, Any]:
        system = None
        if request.system_prompt:
            system = request.system_prompt.content.value
        schema_text = json.dumps(None)
        if request.response_format:
            schema_text = json.dumps(
                request.response_format.schema.value,
                sort_keys=True,
            )
        intent = repr(request.intent)
        if hasattr(request.intent, "to_dict"):
            intent = request.intent.to_dict()
        return {
            "format": name,
            "model": request.model.id,
            "system_prompt_sha": sha(system) if system else None,
            "system_prompt_len": len(system) if system else 0,
            "user_message": request.message.content.value,
            "schema_sha": sha(schema_text),
            "temperature": request.temperature.value if request.temperature else None,
            "top_p": request.top_p.value if request.top_p else None,
            "max_tokens": request.max_tokens.value if request.max_tokens else None,
            "seed": request.seed,
            "reasoning": repr(request.reasoning),
            "intent": intent,
            "tools": json.dumps(
                [tool.to_openai_dict() for tool in request.tools],
                sort_keys=True,
            ),
        }

    @staticmethod
    def default(name: str, request: Request) -> Dict[str, Any]:
        if name == "triage_specialist_phase1_response_format":
            return {
                "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
                "user_goal": {
                    "summary": "goal summary",
                    "expected_outcome": "initial outcome",
                    "agent_response": "",
                },
                "task_category": {"domain": "system", "type": "analysis", "complexity": "low"},
                "next_step": {**NEXT, "recommended_action": "plan"},
            }
        if name == "project_manager_phase2_response_format":
            return {
                "actions": [
                    {
                        "id": "a1",
                        "description": "think",
                        "action_type": "analysis",
                        "dependencies": [],
                        "required_inputs": [],
                        "output": "",
                        "error": "",
                        "mcp_context": {"server_id": "", "tool_name": "", "parameters": {}},
                    },
                    {
                        "id": "a2",
                        "description": "call tool",
                        "action_type": "mcp_tool_call",
                        "mcp_context": {
                            "server_id": "aws_microservice",
                            "tool_name": "get_weather",
                            "parameters": {"city": "Madrid"},
                        },
                        "dependencies": ["a1"],
                        "required_inputs": [],
                        "output": "",
                        "error": "",
                    },
                ],
                "next_step": {**NEXT, "recommended_action": "go"},
                "task_category_complexity": "low",
            }
        if name == "safety_quality_gatekeeper_phase3_response_format":
            return {
                "safety_and_validation": {"sensitive": False, "requires_confirmation": False},
                "next_step": {**NEXT, "recommended_action": "run"},
            }
        match = re.match(r"phase(\d)_single_action_response_format", name)
        if match:
            found = ACTION_ID.search(request.message.content.value)
            action_id = found.group(1) if found else "unknown"
            return {"actions": [{
                "id": action_id,
                "description": "d",
                "action_type": "analysis",
                "dependencies": [],
                "required_inputs": [],
                "error": "",
                "mcp_context": {"server_id": "", "tool_name": "", "parameters": {}},
                "output": f"out-p{match.group(1)}-{action_id}",
            }]}
        if name == "draft_writer_phase7_response_format":
            return {"user_goal": {
                "summary": "s",
                "expected_outcome": "initial outcome",
                "agent_response": "draft answer",
            }}
        if name == "editor_in_chief_phase8_response_format":
            return {
                "user_goal": {
                    "summary": "s",
                    "expected_outcome": "initial outcome",
                    "agent_response": "final answer",
                },
                "next_step": {**NEXT, "status": "complete"},
            }
        if name == "motion_planner_phase20_response_format":
            return {
                "is_motion_request": True,
                "movements": [{"arm": "left", "degrees": 90, "direction": "forward"}],
                "spoken_reply": "Turning my left arm 90 degrees.",
                "next_step": {**NEXT, "status": "complete"},
            }
        if name == "answer_checker_phase9_response_format":
            return {
                "verdict": "answered",
                "answer": "the answer of the user",
                "message_to_user": "",
            }
        raise AssertionError(f"unexpected response format: {name}")
