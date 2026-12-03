"""T-13.6 (ADR-023): what the engine says about its configuration for the dashboard: when it was loaded, the versions kept and how many runs refer to each, why a profile is disabled and
the MCP servers that can be used with **the host name only**."""
import pytest

from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.mappers.inbound.configuration.configuration_mappers import description_of, host_of
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot
from tests.engine.application.catalog.helpers import copy_of_resources
from tests.support.assembly import assembler
from tests.support.fakes import FakeClock

ASSEMBLY = assembler().assemble()


# ---- the host name and nothing else -------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "address, host",
    [
        ("https://mcp.internal.test/mcp", "mcp.internal.test"),
        ("https://user:secret@mcp.internal.test:8443/a/b?key=value#part", "mcp.internal.test"),
        ("http://127.0.0.1:8080/sse", "127.0.0.1"),
        ("${DYNAMICS_MCP_URL}", ""),
        ("https://${HOST_OF_THE_SERVER}/mcp", ""),
        ("", ""),
        (None, ""),
        ("not an address", ""),
    ],
)
def test_the_host_of_an_address_is_the_host_name_and_nothing_else(address, host):
    assert host_of(address) == host
    assert "secret" not in host_of(address) and "key" not in host_of(address)


# ---- the description ---------------------------------------------------------------------------------------------------------------------------------------------

def test_the_description_says_when_it_was_loaded_which_versions_are_kept_and_how_many_runs_refer_to_each():
    first = ConfigurationSnapshot(1, ASSEMBLY, "fingerprint-1", "2026-11-30T10:00:00+01:00")
    catalog = ConfigurationCatalog(first)
    catalog.pin()
    catalog.pin()
    catalog.swap(ConfigurationSnapshot(2, ASSEMBLY, "fingerprint-2", "2026-11-30T11:00:00+01:00"))
    description = description_of(
        catalog.current(),
        catalog.versions(),
        catalog.pins(),
    )
    assert (
        description.version,
        description.loaded_at,
        description.fingerprint,
    ) == (
        2,
        "2026-11-30T11:00:00+01:00",
        "fingerprint-2",
    )
    assert description.kept_versions == (1, 2) and description.pinned == ((1, 2),)
    catalog.unpin(1)
    assert catalog.pins() == ((1, 1),)
    catalog.unpin(1)
    assert catalog.pins() == () and catalog.versions() == (2,)


def test_the_description_lists_the_profiles_that_are_disabled_and_why(tmp_path):
    copy = copy_of_resources(tmp_path)
    description = copy.service.describe_configuration()
    assert description.disabled_reasons == () and description.problems == 0 and "default" in description.profiles
    copy.edit_profile(
        "chat",
        flow="no_such_flow",
    )
    broken = new_service_over(copy)
    described = broken.describe_configuration()
    reasons = dict(described.disabled_reasons)
    assert "chat" in reasons and reasons["chat"] and described.disabled_profiles == ("chat",) and described.problems >= 1


def new_service_over(copy):
    """A service over a catalog assembled again from the files of the copy (one profile is now broken)."""
    from composition_root.dependencies.engine.catalog_dependencies import new_catalog, new_configuration_service

    catalog = new_catalog(
        copy.assembler.assemble(),
        copy.source.fingerprint(),
        "2026-11-30T12:00:00+01:00",
    )
    return new_configuration_service(
        copy.assembler,
        copy.source,
        catalog,
    )


def test_the_mcp_servers_are_described_with_the_host_name_only():
    description = description_of(ConfigurationSnapshot(1, ASSEMBLY, "f"))
    names = [server.name for server in description.mcp_servers]
    assert "dynamics_microservice" in names
    dynamics = [server for server in description.mcp_servers if server.name == "dynamics_microservice"][0]
    assert dynamics.job_protocol == "dynamics_v1" and "customer_orders" in dynamics.allowed_tools and dynamics.transport
    for server in description.mcp_servers:
        assert "${" not in server.host and "/" not in server.host and "?" not in server.host


def test_the_service_gives_its_versions_and_pins_and_the_time_a_reload_made_the_snapshot(tmp_path):
    copy = copy_of_resources(tmp_path)
    clock = FakeClock()
    from composition_root.dependencies.engine.catalog_dependencies import new_configuration_service

    service = new_configuration_service(
        copy.assembler,
        copy.source,
        copy.catalog,
        clock,
    )
    service.catalog.pin()
    copy.edit_profile(
        "chat",
        about="Changed.",
    )
    clock.advance(3600)
    outcome = service.reload()
    assert outcome.status.value == "swapped"
    description = service.describe_configuration()
    assert description.version == 2 and description.kept_versions == (
        1,
        2,
    ) and description.pinned == ((
        1,
        1,
    ),)
    assert description.loaded_at == clock.now().isoformat() and description.loaded_at.startswith("2026-11-18T11:00")
