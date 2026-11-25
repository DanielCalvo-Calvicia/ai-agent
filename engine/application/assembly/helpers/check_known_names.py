from typing import Mapping

from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.known_names import FUNCTION_SLOTS, KnownNames
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.step.step import Step
from engine.domain.base_objects.step.value_objects.step_kind import StepKind

# Used by: `AgentAssembler`; the tests also use it.
# Path: engine/application/assembly/agent_assembler.py
# Used for: The names a declaration may use that only the application knows: the functions an LLM step names (`input`, `apply`, `extra`, the tables of
# `named_functions.py`) and the code step a `kind: code` declaration names (`code_steps.py`).
def check_known_names(steps: Mapping[str, Step], known_names: KnownNames) -> AssemblyReport:
    """The names a declaration may use that only the runtime can run: the functions an LLM step names (`input`, `apply`, `extra`) and the code step a `kind: code` declaration
    names. The engine keeps the name; `known_names` (given by the composition root from the tables of the runtime) says which ones exist, and a name that is not there is a
    mistake and the step is not used. (The names of the pause conditions and of the hooks are enums of the domain.)"""
    report = AssemblyReport()
    for step_name, step in steps.items():
        problem_key = ProblemKey(ProblemKind.STEP_DEFS, step_name)

        if step.kind is StepKind.CODE:
            code_step_name = step_name
            if step.function is not None:
                code_step_name = step.function.value
            known_code_steps = known_names.code_steps
            if code_step_name not in known_code_steps:
                message = f"function {code_step_name!r} is not a code step of the runtime. Code steps: {', '.join(known_code_steps)}"
                report = report.with_problem(problem_key, message)
            continue

        for slot in FUNCTION_SLOTS:
            named_function = getattr(step.functions, slot)
            if named_function is None:
                continue
            known_function_names = known_names.functions_of(slot)
            if named_function.value not in known_function_names:
                message = (
                    f"functions.{slot}: {named_function.value!r} is not a function of the runtime. "
                    f"Functions: {', '.join(known_function_names) or 'none'}"
                )
                report = report.with_problem(problem_key, message)
    return report
