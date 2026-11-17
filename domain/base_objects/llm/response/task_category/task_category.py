from dataclasses import dataclass
from typing import Any, Dict, Mapping

from domain.base_objects.llm.response.task_category.value_objects.task_complexity import TaskComplexity
from domain.base_objects.llm.response.task_category.value_objects.task_domain import TaskDomain
from domain.base_objects.llm.response.task_category.value_objects.task_type import TaskType


@dataclass(frozen=True)
class TaskCategory:
    """schema: task_category. How the triage classifies a request: the domain (it decides which flow answers), the kind of work and how hard it is."""
    domain: TaskDomain
    type: TaskType
    complexity: TaskComplexity

    @classmethod
    def of(cls, domain: str, type: str, complexity: str) -> "TaskCategory":
        return cls(TaskDomain.of(domain), TaskType.of(type), TaskComplexity.of(complexity))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TaskCategory":
        return cls.of(data.get("domain", ""), data.get("type", ""), data.get("complexity", ""))

    def to_dict(self) -> Dict[str, str]:
        return {"domain": self.domain.value, "type": self.type.value, "complexity": self.complexity.value}
