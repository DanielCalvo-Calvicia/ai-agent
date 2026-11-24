from enum import Enum

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `ProblemKind`, `CheckVerdict`, `HookName`, `PauseConditionName`, `PauseKind`, `PrimaryIntent`, `Role`, `ReasoningEffort`, `ActionType`, `Length` and
# 15 more; the tests also use it.
# Path: engine/domain/base_objects/agent_configuration/value_objects/problem_kind.py, session_runtime/domain/base_objects/session_objects/flow_run/value_objects/check_verdict.py,
# engine/domain/base_objects/flow/value_objects/hook_name.py, engine/domain/base_objects/flow/value_objects/pause_condition_name.py,
# engine/domain/base_objects/flow/value_objects/pause_kind.py, engine/domain/base_objects/llm/_shared/intent/value_objects/primary_intent.py,
# engine/domain/base_objects/llm/request/message/value_objects/role.py, engine/domain/base_objects/llm/request/reasoning/value_objects/reasoning_effort.py and 17 more files
# Used for: The base of the enums that are the fixed values of a schema property (`status`, `tone`, `action_type`...).
class ValueEnum(str, Enum):
    """The base of the enums that are the fixed values of a schema property (`status`, `tone`, `action_type`...).

    A member is a text, so it compares equal to its value (`NextStepStatus.RETRY == "retry"`). `of` is the way in from plain
    text: it gives the member or an InvalidValue that names the valid values, so an answer outside the schema says what was wrong.
    """

    @classmethod
    def of(cls, raw_value):
        try:
            return cls(raw_value)
        except (ValueError, TypeError):
            valid = ", ".join(member.value for member in cls)
            raise InvalidValue(f"The {cls.__name__} {raw_value!r} is not one of: {valid}.") from None
