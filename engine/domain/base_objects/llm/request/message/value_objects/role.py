from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `request_of()`, `Message`, `RequestBuilder`, `HistoryEntry`, `build_system_prompt()`; the tests also use it.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/domain/base_objects/llm/request/message/message.py,
# session_runtime/application/runtime/llm/request_builder.py, session_runtime/domain/base_objects/session_objects/session/value_objects/history_entry.py,
# session_runtime/domain/operations/prompting/build_system_prompt.py
# Used for: Who says a message: the system (the rules), the user, the assistant (the model) or a tool (an answer of a tool).
class Role(ValueEnum):
    """Who says a message: the system (the rules), the user, the assistant (the model) or a tool (an answer of a tool)."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"
