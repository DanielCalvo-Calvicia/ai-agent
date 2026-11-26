from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `DefinitionsService`, `definitions_service`.
# Path: engine/application/catalog/definitions_service.py
# Used for: The kinds of definition the agent is made of that can be added, edited or removed while it runs: each is one file (a prompt is a text, the rest are
# JSON).
class DefinitionKind(ValueEnum):
    """The kinds of definition the agent is made of that can be added, edited or removed while it runs: each is one file (a prompt is a text, the rest are JSON). The price list is
    the one that is not part of the assembly: it is read again on every message."""
    PROFILE = "profile"
    FLOW = "flow"
    STEP = "step"
    MODEL_SET = "model_set"
    MCP_SERVER = "mcp_server"
    PROMPT = "prompt"
    STATE_FIELDS = "state_fields"
    PRICE_LIST = "price_list"

    @property
    def is_text(self) -> bool:
        """True for a prompt, which is a text file; every other kind is a JSON object."""
        return self is DefinitionKind.PROMPT
