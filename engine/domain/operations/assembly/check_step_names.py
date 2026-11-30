from typing import Collection, Mapping, Optional

from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.step.step import Step
from engine.domain.base_objects.step.value_objects.step_kind import StepKind
from engine.domain.operations.assembly.check_tool_names import McpServers, check_tool_names
from engine.domain.operations.assembly.runtime_steps import RUNTIME_PROMPT_STEPS


def check_step_names(
    steps: Mapping[str, Step],
    flows: Mapping[str, Flow],
    model_sets: Mapping[str, ModelSet],
    state_fields: Collection[str],
    mcp_servers: Optional[McpServers] = None,
) -> AssemblyReport:
    """The checks that an object cannot make alone because it must know the steps (the objects of a lower layer do not):

    - **flows**: each step a flow lists is declared, and none runs once per action (only the action executor runs those); the tools of the flow and of each
      of its steps name servers and tools that exist;
    - **model sets**: each key but `default` is a step that has a model (a code step has none) or one of the two prompts the runtime runs itself
      (`runtime_steps.py`);
    - **steps**: each field a step reads or writes is one of `state_fields` (the closed catalog of `config/state_fields.json`).

    The problems come back in an AssemblyReport (nothing is raised: a file with a problem disables only what uses it).
    """
    report = AssemblyReport()
    fields = list(state_fields)
    names = ", ".join(steps)

    for flow_name, flow in flows.items():
        key = ProblemKey(ProblemKind.FLOWS, flow_name)
        for index, ref in enumerate(flow.steps):
            step = steps.get(ref.step.value)
            if step is None:
                report = report.with_problem(
                    key,
                    f"steps[{index}]: unknown step {ref.step.value!r}. Steps: {names}",
                )
            elif step.kind is StepKind.LLM_PER_ACTION:
                report = report.with_problem(
                    key,
                    f"steps[{index}]: {ref.step.value!r} runs once per action: only the action executor runs it, a flow cannot list it",
                )
            for problem in check_tool_names(f"steps[{index}].tools", ref.tools, mcp_servers):
                report = report.with_problem(key, problem)
        for problem in check_tool_names("tools", flow.tools, mcp_servers):
            report = report.with_problem(key, problem)

    for set_name, model_set in model_sets.items():
        key = ProblemKey(ProblemKind.MODEL_SETS, set_name)
        for step_name in model_set.steps:
            step = steps.get(step_name)
            if step_name in RUNTIME_PROMPT_STEPS:
                continue
            if step is None:
                report = report.with_problem(key, f"unknown step {step_name!r}. Steps: {names}")
            elif step.kind is StepKind.CODE:
                report = report.with_problem(
                    key,
                    f"{step_name!r} has no model: it is plain code, so a model set cannot name it",
                )

    for step_name, step in steps.items():
        key = ProblemKey(ProblemKind.STEP_DEFS, step_name)
        for which, used in (
            ("reads", [read.field.value for read in step.reads]),
            ("writes", [field.value for field in step.writes]),
        ):
            for field_name in used:
                if field_name not in fields:
                    report = report.with_problem(
                        key,
                        f"{which}: {field_name!r} is not a field of config/state_fields.json. Fields: {', '.join(fields)}",
                    )
        for problem in check_tool_names("tools", step.tools, mcp_servers):
            report = report.with_problem(key, problem)
    return report
