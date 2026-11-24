from typing import Collection, Mapping, Optional

from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.model_set.value_objects.model_choice import ModelChoice
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.step.step import Step
from engine.domain.base_objects.step.value_objects.step_kind import StepKind
from engine.domain.operations.assembly.check_data_flow import check_data_flow
from engine.domain.operations.assembly.check_tool_names import McpServers, check_tool_names
from engine.domain.operations.assembly.runtime_steps import RUNTIME_PROMPT_STEPS

UNCHANGEABLE_PROMPTS = RUNTIME_PROMPT_STEPS         # a prompt the runtime runs itself: it is part of its code, a profile cannot change it
EXECUTOR = "action_executor"                        # the step that runs the per-action steps


def check_profile_references(
    profiles: Mapping[str, Profile],
    flows: Mapping[str, Flow],
    steps: Mapping[str, Step],
    model_sets: Mapping[str, ModelSet],
    state_fields: Mapping[str, Mapping],
    mcp_servers: Optional[McpServers] = None,
) -> AssemblyReport:
    """What a profile needs to work, checked against the flows, steps, model sets and tools it names. A problem disables that profile only.

    - the flow it names exists; the own steps it lists are declared and none runs once per action;
    - each model set a level names exists; each step a level names (`overrides.<step>`, `flows.<flow>.steps.<step>`) has a model; `flows.<flow>` is the flow it
      runs (or one that exists);
    - each `overrides.<step>` that changes a prompt names a step with a prompt (not plain code, not `user_clarification`) that belongs to the flow it runs
      (or a per-action step, when the flow has the action executor);
    - each field of `inputs` and `initial_state` is a field of the catalog (`state_fields`, `config/state_fields.json`);
    - each name in a `tools` (the profile's, each flow change's, each override's) is a server or tool that exists;
    - the data flow of the flow it runs (`check_data_flow`).
    """
    report = AssemblyReport()
    fields = list(state_fields)
    always = [name for name, entry in state_fields.items() if entry.get("always")]
    step_names = ", ".join(steps)

    for name, profile in profiles.items():
        key = ProblemKey(ProblemKind.PROFILES, name)
        problems = []

        # ---- the flow it runs -------------------------------------------------------------------------------------------------------
        flow: Optional[Flow]
        if profile.has_own_steps:
            flow = profile.own_flow
        else:
            flow = flows.get(profile.flow.value)
        if profile.has_own_steps:
            for index, ref in enumerate(profile.own_flow.steps):
                step = steps.get(ref.step.value)
                if step is None:
                    problems.append(f"steps[{index}]: unknown step {ref.step.value!r}. Steps: {step_names}")
                elif step.kind is StepKind.LLM_PER_ACTION:
                    problems.append(f"steps[{index}]: {ref.step.value!r} runs once per action: only the action executor runs it, a flow cannot list it")
                problems += check_tool_names(f"steps[{index}].tools", ref.tools, mcp_servers)
        elif flow is None:
            problems.append(f"unknown flow {profile.flow.value!r}. Flows: {', '.join(flows) or 'none'}")
        flow_name = profile.flow_name.value

        # ---- models -----------------------------------------------------------------------------------------------------------------
        def check_choice(where: str, choice: Optional[ModelChoice]) -> None:
            if choice is not None and choice.set_name is not None and choice.set_name.value not in model_sets:
                problems.append(f"{where}: unknown model set {choice.set_name.value!r}. Model sets: {', '.join(model_sets) or 'none'}")

        def check_model_step(where: str, step_name: str) -> None:
            step = steps.get(step_name)
            if step_name in RUNTIME_PROMPT_STEPS:
                return
            if step is None:
                problems.append(f"{where}: unknown step {step_name!r}. Steps: {step_names}")
            elif step.kind is StepKind.CODE:
                problems.append(f"{where}: {step_name!r} has no model: it is plain code")

        check_choice("models", profile.models)
        for flow_key, change in profile.flows.items():
            if flow_key != flow_name and flow_key not in flows:
                problems.append(f"flows.{flow_key}: unknown flow {flow_key!r}. Flows: {', '.join(flows) or 'none'}")
            check_choice(f"flows.{flow_key}.models", change.models)
            for step_name, choice in change.step_models.items():
                check_model_step(f"flows.{flow_key}.steps", step_name)
                check_choice(f"flows.{flow_key}.steps.{step_name}.models", choice)
            problems += check_tool_names(f"flows.{flow_key}.tools", change.tools, mcp_servers)

        # ---- overrides --------------------------------------------------------------------------------------------------------------
        for step_name, override in profile.overrides.items():
            where = f"overrides.{step_name}"
            if override.models is not None:
                check_model_step(where, step_name)
                check_choice(f"{where}.models", override.models)
            problems += check_tool_names(f"{where}.tools", override.tools, mcp_servers)
            if override.changes_prompt:
                step = steps.get(step_name)
                if step is None and step_name not in UNCHANGEABLE_PROMPTS:
                    problems.append(f"{where}: unknown step {step_name!r}. Steps: {step_names}")
                elif step_name in UNCHANGEABLE_PROMPTS or step.kind is StepKind.CODE:
                    problems.append(f"{where}: the step {step_name!r} has no prompt a profile can change")
                elif flow is not None and step_name not in flow.step_names and not (step.kind is StepKind.LLM_PER_ACTION and EXECUTOR in flow.step_names):
                    problems.append(f"{where}: {step_name!r} is not a step of the flow this profile runs")

        # ---- inputs, initial state, tools ---------------------------------------------------------------------------------------------
        for which, names in (
            ("inputs.requires", profile.inputs.required_names),
            ("inputs.accepts", profile.inputs.accepted_names),
        ):
            for field_name in names:
                if field_name not in fields:
                    problems.append(f"{which}: {field_name!r} is not a field of config/state_fields.json")
        for field_name in profile.initial_state:
            if field_name not in fields:
                problems.append(f"initial_state: {field_name!r} is not a field of config/state_fields.json")
        problems += check_tool_names("tools", profile.tools, mcp_servers)

        # ---- the data flow -----------------------------------------------------------------------------------------------------------
        if flow is not None:
            problems += check_data_flow(
                flow_name if not profile.has_own_steps else "steps",
                flow,
                steps,
                profile.inputs.required_names,
                profile.initial_state,
                always,
            )

        for problem in problems:
            report = report.with_problem(key, problem)
    return report
