from typing import Optional

from engine.application.dtos.outbound.llm import GenericResponse, Request, TokensUsage
from engine.application.mappers.outbound.model.provider_answer_mapper import generic_response_of
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort

USAGE = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
TRIAGE_GOAL = {
    "summary": "s",
    "expected_outcome": "The user hears a scripted answer.",
    "agent_response": "",
}
GOAL = {
    "summary": "s",
    "expected_outcome": "The user hears a scripted answer.",
    "agent_response": "A scripted answer.",
}
PROCEED = {"status": "proceed", "ready_to_execute": True}

# What a scripted model answers to each structured step, by the name of the format it is asked for (the `format_name` of `step_defs/`).
ANSWERS = {
    "triage_specialist_phase1_response_format": {
        "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
        "user_goal": TRIAGE_GOAL,
        "task_category": {"domain": "system", "type": "analysis", "complexity": "low"},
        "next_step": PROCEED,
    },
    "project_manager_phase2_response_format": {"actions": [], "next_step": PROCEED},
    "safety_quality_gatekeeper_phase3_response_format": {
        "safety_and_validation": {"requires_confirmation": False, "sensitive": False},
        "next_step": PROCEED,
    },
    "draft_writer_phase7_response_format": {"user_goal": GOAL},
    "editor_in_chief_phase8_response_format": {
        "user_goal": GOAL,
        "next_step": {"status": "complete"},
    },
    "emotion_reader_phase30_response_format": {"emotion": "joy", "intensity": 4, "improvised": []},
    "motion_planner_phase20_response_format": {
        "is_motion_request": False,
        "spoken_reply": "I only move my arms.",
        "movements": [],
        "next_step": PROCEED,
    },
    "answer_writer_phase51_response_format": {"user_goal": GOAL},
}


# Used by: `main()`.
# Path: scripts/run_profile.py
# Used for: A model that answers every step of every profile with a fixed, valid answer, so `scripts/run_profile.py --mock` runs a profile with no keys and no
# cost.
class MockLLM(LLMOutboundPort):
    """A model that answers every step of every profile with a fixed, valid answer, so `scripts/run_profile.py --mock` runs a profile with no keys and no cost. It is not a
    test double of the test suite (those are in `tests/support/fakes/`): it answers by the format asked for and never fails."""

    def is_available(self) -> bool:
        return True

    def ask(self, request: Request, tools: Optional[McpToolsPort] = None) -> GenericResponse:
        if request.response_format is None:
            return GenericResponse(
                text="A scripted answer.",
                tokens_usage=TokensUsage(10, 5, 15),
            )
        name = request.response_format.name.value
        if name not in ANSWERS:
            raise KeyError(f"the scripted model has no answer for the format {name!r}")
        return generic_response_of(
            ANSWERS[name],
            USAGE,
            request.model.id,
            request.model.provider,
        )
