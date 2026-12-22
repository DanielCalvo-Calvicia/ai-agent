from typing import Mapping

from engine.application.ports.outbound.resource_port import ResourcePort
from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.step.step import Step

SCHEMAS_ROOT = "schema/response"


# Used by: `new_assembler()`, `AgentAssembler`, `PackAssembler`, `CandidateAssembly`; the tests also use it.
# Path: composition_root/dependencies/engine/assembly_dependencies.py, engine/application/assembly/agent_assembler.py,
# engine/application/assembly/pack_assembler.py, engine/application/catalog/candidate_assembly.py
# Used for: Every file of `schema/response/` a step names exists, is JSON, and has the key the step takes from it (the pieces of an answer, and the actions
# schema of a step run once per action).
class FileExistenceCheck:
    """Every file of `schema/response/` a step names exists, is JSON, and has the key the step takes from it (the pieces of an answer, and the actions schema of a step run once
    per action). The domain keeps the names; whether the files are there is a thing only the application can see. The prompt files are read by `PromptReader`, which fails
    on a missing one. It was `_check_pieces` and `_schema_file` of the old assembly."""

    _resources: ResourcePort

    def __init__(self, resources: ResourcePort) -> None:
        self._resources = resources

    def check(self, steps: Mapping[str, Step]) -> AssemblyReport:
        report = AssemblyReport()
        for name, step in steps.items():
            if step.answer is None:
                continue
            key = ProblemKey(ProblemKind.STEP_DEFS, name)
            if step.answer.schema_file is not None:
                if self._load(step.answer.schema_file) is None:
                    report = report.with_problem(
                        key,
                        f"answer.schema_file: the schema file {step.answer.schema_file!r} does not exist in schema/response/",
                    )
                continue
            for index, piece in enumerate(step.answer.pieces):
                loaded = self._load(piece.schema.file)
                if loaded is None:
                    report = report.with_problem(
                        key,
                        f"answer.pieces[{index}]: the schema file {piece.schema.file!r} does not exist in schema/response/",
                    )
                elif not piece.mcp_servers and piece.schema.key not in loaded:
                    report = report.with_problem(
                        key,
                        f"answer.pieces[{index}]: the file {piece.schema.file!r} has no key {piece.schema.key!r}",
                    )
        return report

    def _load(self, file: str):
        try:
            schema_content = self._resources.read_json(f"{SCHEMAS_ROOT}/{file}")
        except (OSError, ValueError):
            return None
        if isinstance(schema_content, dict):
            return schema_content
        return None
