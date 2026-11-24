from typing import Mapping

from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.profile.profile import Profile


# Used by: `AgentAssembler`; the tests also use it.
# Path: application/engine/assembly/agent_assembler.py
# Used for: A file with a problem disables what uses it.
class DependentProblems:
    """A file with a problem disables what uses it. A step with a problem disables every flow that lists it, a flow with a problem (or one with a step that has one) every
    profile that runs it, and a model set with a problem every profile that names it. The message says which file and why, as the old assembly did (`the flow X cannot be used:
    ...`). A file nobody uses disables nothing."""

    def spread(self, report: AssemblyReport, flows: Mapping[str, Flow], profiles: Mapping[str, Profile]) -> AssemblyReport:
        def first(kind: ProblemKind, name: str):
            messages = report.problems_of(ProblemKey(kind, name))
            return messages[0] if messages else None

        updated_report = report
        for name, flow in flows.items():
            for step_name in flow.step_names:
                reason = first(ProblemKind.STEP_DEFS, step_name)
                if reason:
                    updated_report = updated_report.with_problem(
                        ProblemKey(ProblemKind.FLOWS, name),
                        f"the step {step_name!r} cannot be used: {reason}",
                    )
        report = updated_report
        for name, profile in profiles.items():
            key = ProblemKey(ProblemKind.PROFILES, name)
            flow_name = None if profile.has_own_steps else profile.flow.value
            if flow_name is not None and first(ProblemKind.FLOWS, flow_name):
                updated_report = updated_report.with_problem(
                    key,
                    f"the flow {flow_name!r} cannot be used: {first(ProblemKind.FLOWS, flow_name)}",
                )
            for step_name in (profile.own_flow.step_names if profile.has_own_steps else ()):
                if first(ProblemKind.STEP_DEFS, step_name):
                    updated_report = updated_report.with_problem(
                        key,
                        f"the step {step_name!r} cannot be used: {first(ProblemKind.STEP_DEFS, step_name)}",
                    )
            for set_name in self._set_names(profile):
                if first(ProblemKind.MODEL_SETS, set_name):
                    updated_report = updated_report.with_problem(
                        key,
                        f"the model set {set_name!r} cannot be used: {first(ProblemKind.MODEL_SETS, set_name)}",
                    )
        return updated_report

    @staticmethod
    def _set_names(profile: Profile):
        choices = [profile.models]
        for change in profile.flows.values():
            choices.append(change.models)
        for change in profile.flows.values():
            for choice in change.step_models.values():
                choices.append(choice)
        for override in profile.overrides.values():
            choices.append(override.models)
        set_names = set()
        for choice in choices:
            if choice is not None and choice.set_name is not None:
                set_names.add(choice.set_name.value)
        return sorted(set_names)
