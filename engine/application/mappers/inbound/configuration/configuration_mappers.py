"""What the configuration door says, from the objects of the engine: the description of a snapshot and the result of a reload, as plain data."""
import re
from typing import Optional, Tuple

from engine.application.dtos.inbound.configuration.configuration_description_dto import ConfigurationDescriptionDTO
from engine.application.dtos.inbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from engine.application.dtos.inbound.configuration.mcp_server_description_dto import McpServerDescriptionDTO
from engine.application.dtos.inbound.configuration.pack_configuration_dto import PackConfigurationDTO
from engine.application.dtos.inbound.configuration.reload_result_dto import ReloadResultDTO
from engine.domain.base_objects.agent_configuration.value_objects.configuration_change import ConfigurationChange
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot


ADDRESS_HOST = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://(?:[^/@?#]*@)?(?P<host>\[[^\]]+\]|[^/:?#@\s]+)")


def host_of(address: Optional[str]) -> str:
    """The host name of an address and nothing else (no scheme, path, query, user info or port); empty when there is no address or it is still a variable of the file (`${NAME}`)."""
    if not address or "${" in address:
        return ""
    found = ADDRESS_HOST.match(address.strip())
    if found is None:
        return ""
    host = found.group("host")
    return host.strip("[]").lower()


def description_of(snapshot: ConfigurationSnapshot, kept_versions: Tuple[int, ...] = (), pins: Tuple[Tuple[int, int], ...] = ()) -> ConfigurationDescriptionDTO:
    """The names a snapshot holds, with its version, fingerprint, when it was loaded, the versions the catalog keeps and how many runs refer to each, why a profile is disabled and the
    MCP servers that can be used (host name only). No declaration leaves the engine."""
    configuration = snapshot.assembly.configuration
    profile_names = tuple(sorted(configuration.profiles))
    flow_names = tuple(sorted(configuration.flows))
    step_names = tuple(sorted(configuration.steps))
    if snapshot.packed is not None:
        profile_names = tuple(snapshot.packed.public_profiles())
        flow_names = _names_of_packs(snapshot, "flows")
        step_names = _names_of_packs(snapshot, "steps")
    servers = []
    for server in snapshot.assembly.mcp_servers:
        allowed = None
        if server.allowed_tools is not None:
            allowed = tuple(server.allowed_tools)
        servers.append(McpServerDescriptionDTO(
            name=server.name.value,
            transport=server.transport.value,
            host=host_of(server.url),
            allowed_tools=allowed,
            job_protocol=server.jobs.protocol,
        ))
    reasons = []
    for profile_name, reason in sorted(configuration.disabled().items()):
        reasons.append((profile_name, reason))
    return ConfigurationDescriptionDTO(
        version=snapshot.version,
        fingerprint=snapshot.fingerprint,
        profiles=profile_names,
        flows=flow_names,
        steps=step_names,
        disabled_profiles=tuple(sorted(configuration.disabled())),
        loaded_at=snapshot.loaded_at,
        kept_versions=tuple(kept_versions),
        pinned=tuple(pins),
        disabled_reasons=tuple(reasons),
        problems=len(configuration.all_problems()),
        mcp_servers=tuple(servers),
        mcp_errors=tuple(sorted(snapshot.assembly.mcp_errors)),
    )


def _names_of_packs(snapshot: ConfigurationSnapshot, kind: str) -> Tuple[str, ...]:
    """The flows or the steps of every pack, each as `<pack>/<name>` (a name is local to its pack)."""
    names = []
    for pack_name in snapshot.packed.pack_names:
        configuration = snapshot.packed.assemblies[pack_name].configuration
        for name in getattr(configuration, kind):
            names.append(f"{pack_name}/{name}")
    return tuple(sorted(names))


def reload_result_of(status: str, version: int, reason: str, change: Optional[ConfigurationChange], dropped_versions: Tuple[int, ...]) -> ReloadResultDTO:
    """How a reload came out, as plain data (the fields of a `ReloadOutcome`, so a mapper does not import the catalog)."""
    profiles_added = ()
    profiles_removed = ()
    profiles_changed = ()
    if change is not None:
        profiles_added = change.profiles_added
        profiles_removed = change.profiles_removed
        profiles_changed = change.profiles_changed
    return ReloadResultDTO(
        status=status,
        version=version,
        reason=reason,
        profiles_added=profiles_added,
        profiles_removed=profiles_removed,
        profiles_changed=profiles_changed,
        dropped_versions=dropped_versions,
    )


def snapshot_dto_of(snapshot: ConfigurationSnapshot) -> ConfigurationSnapshotDTO:
    """What the runtime reads of a snapshot to serve a message: the configuration, the hash of each profile that can run and what each does to the prompts."""
    assembly = snapshot.assembly
    hashes = {}
    for name in assembly.configuration.profiles:
        hashes[name] = assembly.hashes.hash_of(name)
    packs = {}
    if snapshot.packed is not None:
        for pack_name in snapshot.packed.pack_names:
            pack_assembly = snapshot.packed.assemblies[pack_name]
            pack_hashes = {}
            for name in pack_assembly.configuration.profiles:
                pack_hashes[name] = pack_assembly.hashes.hash_of(name)
            packs[pack_name] = PackConfigurationDTO(
                configuration=pack_assembly.configuration,
                profile_hashes=pack_hashes,
                prompt_overrides=pack_assembly.prompt_overrides,
            )
    return ConfigurationSnapshotDTO(
        version=snapshot.version,
        fingerprint=snapshot.fingerprint,
        configuration=assembly.configuration,
        profile_hashes=hashes,
        prompt_overrides=assembly.prompt_overrides,
        packs=packs,
    )
