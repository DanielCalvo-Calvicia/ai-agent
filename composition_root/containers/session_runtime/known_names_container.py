from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames


def known_names() -> KnownNames:
    """What the runtime can run (its code steps and the functions of its steps), to give to the assembly of the engine, which only keeps the names a declaration gives."""
    return new_known_names()
