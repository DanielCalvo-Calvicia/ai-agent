from typing import Collection, List, Mapping

from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.step.step import Step
from engine.domain.base_objects.step.value_objects.step_kind import StepKind

RESULT_FIELD = "user_goal"      # the session keeps the input and the output of a request in it


def check_data_flow(
    label: str,
    flow: Flow,
    steps: Mapping[str, Step],
    required_inputs: Collection[str],
    initial_fields: Collection[str],
    always_fields: Collection[str],
) -> List[str]:
    """The problems of the data flow of the flow a profile runs: every step reads only what is there when it runs, and the step the result comes from writes
    the `user_goal`.

    What is there when a step runs: the fields that always exist (`always_fields`, the `always` ones of `config/state_fields.json`), the inputs the profile
    requires, the `initial_state` fields and whatever the steps before it write. A field it reads with `?` (optional) need not be there. The result step is
    exempt when it is plain code (it writes nothing the session keeps). `label` names the flow in the message (the flow's name, or `steps` for a profile's own).
    A flow with a step that is not declared has nothing to say here: that is `check_step_names`.
    """
    if any(ref.step.value not in steps for ref in flow.steps):
        return []

    problems: List[str] = []
    available = set(always_fields) | set(required_inputs) | set(initial_fields)
    for ref in flow.steps:
        step = steps[ref.step.value]
        for read in step.reads:
            if not read.optional and read.field.value not in available:
                problems.append(f"{label}: {step.name.value!r} reads {read.field.value!r} but no step before it writes it, no required input gives it "
                                f"and no initial_state gives it")
        available |= {field.value for field in step.writes}

    result_step = steps[flow.result_from.value]
    if result_step.kind is not StepKind.CODE and RESULT_FIELD not in {field.value for field in result_step.writes}:
        problems.append(f"the result step {result_step.name.value!r} does not write {RESULT_FIELD}: the session keeps the input and the output of a request in it")
    return problems
