from engine.application.ports.outbound.resource_port import ResourcePort
from engine.infrastructure.outbound.config.file_resources import FileResources


def new_resources(resources_root: str) -> ResourcePort:
    """The files that ship with the project (prompts, schemas, prices), read by a path relative to `resources/`."""
    return FileResources(resources_root)
