from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.dependencies.engine.assembly_dependencies import new_assembler
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult


def assemble_configuration(platform: PlatformContainer) -> AssemblyResult:
    """Assembles the whole agent from the files once, at start: every profile, flow, step declaration and model set, checked, with the report of what was wrong."""
    assembler = new_assembler(platform.config_source, platform.resources)
    return assembler.assemble()
