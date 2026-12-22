from dataclasses import dataclass
from typing import ClassVar

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `FlowName`, `ServerName`, `ModelSetName`, `LocalProfileName`, `PackName`, `ProfileName`, `FormatName`, `FunctionName`, `StateField`, `StepName` and
# 17 more.
# Path: engine/domain/base_objects/flow/value_objects/flow_name.py, engine/domain/base_objects/mcp/value_objects/server_name.py,
# engine/domain/base_objects/model_set/value_objects/model_set_name.py, engine/domain/base_objects/pack/value_objects/local_profile_name.py,
# engine/domain/base_objects/pack/value_objects/pack_name.py, engine/domain/base_objects/profile/value_objects/profile_name.py,
# engine/domain/base_objects/step/value_objects/format_name.py, engine/domain/base_objects/step/value_objects/function_name.py and 19 more files
# Used for: The base of the value objects that are one text that is never blank (`Summary`, `ActionId`, `ToolName`...).
@dataclass(frozen=True)
class NonBlankText:
    """The base of the value objects that are one text that is never blank (`Summary`, `ActionId`, `ToolName`...).

    A subclass is a one-line class that names itself in `label`, so the message of a refusal says which value was wrong.
    """
    value: str
    label: ClassVar[str] = "The text"

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise InvalidValue(f"{self.label} cannot be empty.")
