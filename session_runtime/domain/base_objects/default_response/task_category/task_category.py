from dataclasses import dataclass
from typing import Any, Dict, Mapping

from session_runtime.domain.base_objects.default_response.task_category.value_objects.task_complexity import TaskComplexity
from session_runtime.domain.base_objects.default_response.task_category.value_objects.task_domain import TaskDomain
from session_runtime.domain.base_objects.default_response.task_category.value_objects.task_type import TaskType


# Used by: `FlowState`, `Response`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py, session_runtime/domain/base_objects/default_response/response.py
# Used for: the field `task_category` of the answer schema the models write.
@dataclass(frozen=True)
class TaskCategory:
    """schema: task_category. How the triage classifies a request: the domain (it decides which flow answers), the kind of work and how hard it is."""
    domain: TaskDomain
    type: TaskType
    complexity: TaskComplexity

    @classmethod
    def of(cls, domain: str, type: str, complexity: str) -> "TaskCategory":
        return cls(
            TaskDomain.of(domain),
            TaskType.of(type),
            TaskComplexity.of(complexity),
        )

    @classmethod
    def from_dict(cls, category_dict: Mapping[str, Any]) -> "TaskCategory":
        return cls.of(
            category_dict.get("domain", ""),
            category_dict.get("type", ""),
            category_dict.get("complexity", ""),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "domain": self.domain.value,
            "type": self.type.value,
            "complexity": self.complexity.value,
        }
