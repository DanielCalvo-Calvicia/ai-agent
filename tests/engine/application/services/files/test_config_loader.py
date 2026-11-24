"""T-10.9: everything read once through the configuration source (`build_snapshot` of the old code and the cases of `old/tests/test_config_source.py` about it)."""
from engine.application.services.files.config_loader import ConfigLoader
from engine.application.dtos.outbound.config import Loaded
from tests.application.engine.assembly.helpers import real_items
from tests.application.fakes import FakeConfigSource, RepositoryConfigSource


def test_the_real_files_are_read_into_a_snapshot_with_no_error():
    snapshot = ConfigLoader(RepositoryConfigSource()).load()
    assert len(snapshot.profiles) == 9 and len(snapshot.flows) == 6 and len(snapshot.step_defs) == 16 and len(snapshot.model_sets) == 11
    assert snapshot.errors == {} and not snapshot.has_errors() and "message" in snapshot.state_fields and snapshot.state_fields["message"]["always"] is True


def test_the_unverified_profiles_are_not_loaded():
    assert not any(name.startswith("_") for name in ConfigLoader(RepositoryConfigSource()).load().profiles)


def test_a_file_that_could_not_be_read_is_kept_in_the_errors_by_kind_and_name():
    items = real_items()
    source = FakeConfigSource(
        items,
        {
            "flows": {"broken": "flows/broken.json: not JSON"},
            "profiles": {"oops": "profiles/oops.json: cannot be read"},
        },
    )
    snapshot = ConfigLoader(source).load()
    assert snapshot.errors == {
        "flows/broken": "flows/broken.json: not JSON",
        "profiles/oops": "profiles/oops.json: cannot be read",
    }
    assert "broken" not in snapshot.flows and len(snapshot.flows) == 6


def test_a_file_with_no_or_a_wrong_version_is_an_error_and_left_out():
    items = real_items()
    del items["flows"]["fast"]["schema_version"]
    items["profiles"]["chat"]["schema_version"] = 7
    snapshot = ConfigLoader(FakeConfigSource(items)).load()
    assert snapshot.errors["flows/fast"] == "flows/fast.json has no integer schema_version" and "not supported" in snapshot.errors["profiles/chat"]
    assert "fast" not in snapshot.flows and "chat" not in snapshot.profiles and "special" in snapshot.profiles


def test_the_catalog_of_fields_that_cannot_be_read_is_an_error_under_its_own_name():
    class _Source(FakeConfigSource):
        def load_state_fields(self):
            return Loaded(errors={"state_fields": "config/state_fields.json must hold an object `fields`"})

    snapshot = ConfigLoader(_Source(real_items())).load()
    assert snapshot.errors == {"state_fields": "config/state_fields.json must hold an object `fields`"} and snapshot.state_fields == {}


def test_the_mcp_servers_become_domain_objects():
    servers, errors = ConfigLoader(RepositoryConfigSource()).mcp_servers()
    names = [server.name.value for server in servers]
    assert errors == {} and "dynamics_microservice" in names
    dynamics = next(server for server in servers if server.name.value == "dynamics_microservice")
    assert dynamics.allows_tool("customer_orders") and not dynamics.allows_tool("run_query") and dynamics.jobs.follows_jobs


def test_a_server_the_domain_refuses_is_left_out_with_its_name_and_the_reason_and_the_others_stay():
    items = real_items()
    items["mcp_servers"]["bad_server"] = {"type": "streamable_http"}                 # needs a url
    items["mcp_servers"]["typo_server"] = {"type": "sse", "url": "http://x", "surprise": 1}
    servers, errors = ConfigLoader(FakeConfigSource(items)).mcp_servers()
    assert set(errors) == {
        "bad_server",
        "typo_server",
    } and "needs a url" in errors["bad_server"] and "surprise" in errors["typo_server"]
    kept_names = [server.name.value for server in servers]
    assert "dynamics_microservice" in kept_names and "bad_server" not in kept_names


def test_the_errors_of_the_source_about_servers_are_kept():
    source = FakeConfigSource(
        real_items(),
        {"mcp_servers": {"gone": "mcps/gone.json: not JSON"}},
    )
    assert ConfigLoader(source).mcp_servers()[1] == {"gone": "mcps/gone.json: not JSON"}
