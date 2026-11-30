from typing import Iterable, Optional

from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord


def message_cost(records: Iterable[RequestRecord]) -> Optional[CostUsd]:
    """The cost in US dollars of the calls that have a price; None when no call has one (not zero: unknown)."""
    costs = []
    for record in records:
        if record.cost_usd is not None:
            costs.append(float(record.cost_usd))
    return CostUsd(sum(costs)) if costs else None
