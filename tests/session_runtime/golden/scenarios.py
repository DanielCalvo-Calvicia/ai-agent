"""The scenarios of the golden test (the `SCENARIOS` of the old `test_flow_golden.py`) and what each runs.

The old test ran the CLIENT's chain (`brain_chain.py`: identification, then the profile of the domain). The service runs ONE profile per message, so a scenario here names the profiles
it runs in order: `["special"]` (its own triage included: the same requests as identification plus the special steps without a triage), or `["identification", "chat"]` /
`["identification", "movement"]` (the second gets the first one's answer as `inputs`)."""
from typing import Any, Dict

PM = "project_manager_phase2_response_format"
GATE = "safety_quality_gatekeeper_phase3_response_format"
TRIAGE = "triage_specialist_phase1_response_format"
NEXT = {
    "ready_to_execute": True,
    "status": "proceed",
    "recommended_action": "",
    "blocking_reason": "",
    "requested_user_input": [],
}


def action(action_id, action_type="analysis", dependencies=(), subactions=(), required_inputs=()):
    """One planned action, shaped like the LLM answers it."""
    mcp = {
        "server_id": "",
        "tool_name": "",
        "parameters": {},
    }
    if action_type == "mcp_tool_call":
        mcp = {
            "server_id": "aws_microservice",
            "tool_name": "get_weather",
            "parameters": {"city": "Madrid"},
        }
    return {
        "id": action_id,
        "description": f"step {action_id}",
        "action_type": action_type,
        "dependencies": list(dependencies),
        "required_inputs": list(required_inputs),
        "mcp_context": mcp,
        "output": "",
        "error": "",
        "subactions": list(subactions),
    }


def plan(*actions):
    return {"actions": list(actions), "task_category_complexity": "low", "next_step": NEXT}


def triage_for(domain):
    """The triage answer that sends the message to the flow of this domain."""
    return {
        "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
        "user_goal": {
            "summary": "goal summary",
            "expected_outcome": "initial outcome",
            "agent_response": "",
        },
        "task_category": {"domain": domain, "type": "generation", "complexity": "low"},
        "next_step": NEXT,
    }


def no_result(request):
    """The MCP operator answers without an output (the tool failed)."""
    import re
    found = re.search(r'"id": "([^"]+)"', request.message.content.value)
    return {"actions": [{
        **action(
            found.group(1),
            "mcp_tool_call",
        ),
        "error": "tool unavailable",
    }]}


SCENARIOS: Dict[str, Dict[str, Any]] = {
    "full_path_with_mcp": {"message": "what is the weather", "llm": {}, "run": ["special"]},
    "no_actions": {
        "message": "hello",
        "llm": {"overrides": {PM: {
            "actions": [],
            "next_step": NEXT,
            "task_category_complexity": "low",
        }}},
        "run": ["special"],
    },
    "pause_after_project_manager": {
        "message": "send it",
        "run": ["special"],
        "llm": {"overrides": {PM: {
            "actions": [action("a1", required_inputs=["recipient"])],
            "next_step": {
                **NEXT,
                "ready_to_execute": False,
                "status": "awaiting_user_input",
                "blocking_reason": "missing recipient",
                "requested_user_input": ["who is the recipient?"],
            },
            "task_category_complexity": "low",
        }}},
    },
    "pause_after_gatekeeper": {
        "message": "delete everything",
        "run": ["special"],
        "llm": {"overrides": {GATE: {
            "safety_and_validation": {"sensitive": True, "requires_confirmation": True},
            "next_step": {
                **NEXT,
                "ready_to_execute": False,
                "status": "awaiting_confirmation",
                "blocking_reason": "destructive",
            },
        }}},
    },
    "pause_without_details": {
        "message": "do the thing",
        "run": ["special"],
        "llm": {"overrides": {PM: {
            "actions": [],
            "next_step": {**NEXT, "ready_to_execute": False, "status": "awaiting_user_input"},
            "task_category_complexity": "low",
        }}},
    },
    "mcp_blocked_by_confirmation": {
        "message": "read my files",
        "run": ["special"],
        "llm": {"overrides": {GATE: {
            "safety_and_validation": {"sensitive": True, "requires_confirmation": True},
            "next_step": NEXT,
        }}},
    },
    "action_with_subactions": {
        "message": "plan my day",
        "run": ["special"],
        "llm": {"overrides": {PM: plan(
            action(
                "1",
                subactions=[action("1.1"), action("1.2", dependencies=["1.1"])],
            ),
            action("2", dependencies=["1"]),
        )}},
    },
    "mcp_result_feeds_a_cognitive_action": {
        "message": "tell me if I need an umbrella",
        "run": ["special"],
        "llm": {"overrides": {PM: plan(
            action("2", dependencies=["1"]),
            action("1", "mcp_tool_call"),
        )}},
    },
    "mcp_tool_fails_then_dependents_are_skipped": {
        "message": "tell me if I need an umbrella",
        "run": ["special"],
        "llm": {"overrides": {
            PM: plan(
                action("1", "mcp_tool_call"),
                action("2", dependencies=["1"]),
                action("3"),
            ),
            "phase5_single_action_response_format": no_result,
        }},
    },
    "unknown_and_circular_dependencies": {
        "message": "do it",
        "run": ["special"],
        "llm": {"overrides": {PM: plan(
            action("1", dependencies=["9"]),
            action("2", dependencies=["3"]),
            action("3", dependencies=["2"]),
            action("4"),
        )}},
    },
    "communication_goes_to_the_conversation_flow": {
        "message": "hello there",
        "run": ["identification", "chat"],
        "llm": {"overrides": {TRIAGE: triage_for("communication")}},
    },
    "movement_goes_to_the_movement_flow_and_is_announced": {
        "message": "raise your left arm a quarter turn",
        "run": ["identification", "movement"],
        "llm": {"overrides": {TRIAGE: triage_for("movement")}},
    },
    "movement_that_brain_does_not_want_spoken": {
        "message": "raise your left arm a quarter turn",
        "speak_movements": False,
        "run": ["identification", "movement"],
        "llm": {"overrides": {TRIAGE: triage_for("movement")}},
    },
    "pause_after_triage": {
        "message": "do the thing",
        "run": ["special"],
        "llm": {"overrides": {TRIAGE: {
            "intent": {"primary": "clarification_request", "secondary": [], "confidence": 0.5},
            "user_goal": {
                "summary": "unclear",
                "expected_outcome": "unclear",
                "agent_response": "",
            },
            "task_category": {"domain": "system", "type": "analysis", "complexity": "low"},
            "next_step": {
                **NEXT,
                "ready_to_execute": False,
                "status": "awaiting_user_input",
                "recommended_action": "ask_user_for_missing_information",
                "blocking_reason": "the request is not clear",
                "requested_user_input": ["What do you want me to do?"],
            },
        }}},
    },
}

FAST_SELECTION = {
    "tool_selector_phase50_response_format": {
        "actions": [{**action("1", "generation"), "description": "Greet the user back, briefly."}],
        "next_step": NEXT,
    },
    "answer_writer_phase51_response_format": {"user_goal": {
        "summary": "greeting",
        "expected_outcome": "The user is greeted back.",
        "agent_response": "Hello! How can I help?",
    }},
}
COMMUNICATION = SCENARIOS["communication_goes_to_the_conversation_flow"]["llm"]["overrides"]

# One block per PROFILE (T-05.10): the same recording for the profile alone, with its own models (the real profile), run the way the service runs it.
PROFILE_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "profile_identification": {
        "profile": "identification",
        "message": "hello there",
        "llm": {"overrides": COMMUNICATION},
    },
    "profile_chat": {
        "profile": "chat",
        "message": "hello there",
        "llm": {},
        "inputs_from": {"profile": "identification", "overrides": COMMUNICATION},
    },
    "profile_special": {
        "profile": "special",
        "message": "hello",
        "llm": SCENARIOS["no_actions"]["llm"],
    },
    "profile_movement": {
        "profile": "movement",
        "message": "raise your left arm a quarter turn",
        "llm": {"overrides": {TRIAGE: triage_for("movement")}},
        "inputs_from": {"profile": "identification", "overrides": {TRIAGE: triage_for("movement")}},
    },
    "profile_gesture": {
        "profile": "gesture",
        "message": "hello there",
        "llm": {"overrides": {"emotion_reader_phase30_response_format": {
            "emotion": "joy",
            "intensity": 4,
            "improvised": [],
        }}},
        "inputs": {"reply": "Hello! How can I help you today?"},
    },
    "profile_dynamics_fast": {
        "profile": "dynamics_fast",
        "message": "hello there",
        "llm": {"overrides": FAST_SELECTION},
        "inputs_from": {"profile": "identification", "overrides": COMMUNICATION},
    },
    "profile_dynamics_fast_triage": {
        "profile": "dynamics_fast_triage",
        "message": "hello there",
        "llm": {"overrides": {**COMMUNICATION, **FAST_SELECTION}},
    },
}
