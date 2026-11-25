from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.dependencies.engine.assembly_dependencies import new_assembler
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames


def assemble_configuration(platform: PlatformContainer, known_names: KnownNames) -> AssemblyResult:
    """Assembles the whole agent from the files once, at start: every profile, flow, step declaration and model set, checked (the names a declaration may use are `known_names`, given by the runtime), with the report of what was wrong."""
    assembler = new_assembler(platform.config_source, platform.resources, known_names)
    return assembler.assemble()
