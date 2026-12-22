"""T-12.20: a definition is added, changed or removed while the service runs; it is assembled in memory with the same checks as the start BEFORE a file is written."""
import json

import pytest

from composition_root.dependencies.engine.catalog_dependencies import new_definitions_service
from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.application.dtos.inbound.definitions.definition_dto import DefinitionDTO
from engine.infrastructure.outbound.config.file_resources import FileResources
from engine.application.catalog.definitions_service import DefinitionsService
from tests.engine.application.catalog.helpers import Copy, copy_of_resources


class Fixture:
    copy: Copy
    definitions: DefinitionsService

    def __init__(self, tmp_path):
        self.copy = copy_of_resources(tmp_path)
        self.definitions = new_definitions_service(
            self.copy.source,
            FileResources(str(self.copy.folder)),
            new_known_names(),
            self.copy.service,
        )

    def path(self, *parts):
        return self.copy.folder.joinpath(*parts)

    def json(self, *parts):
        return json.loads(self.path(*parts).read_text(encoding="utf-8"))

    def upsert(self, kind, name, content):
        return self.definitions.upsert_definition(DefinitionDTO(kind, name, content))

    @property
    def version(self):
        return self.copy.service.version()

    @property
    def configuration(self):
        return self.copy.service.current().assembly.configuration


@pytest.fixture
def world(tmp_path):
    return Fixture(tmp_path)


# ---- profiles ---------------------------------------------------------------------------------------------------------------------------

def test_a_profile_is_added_changed_and_removed(world):
    chat = world.json("profiles", "chat.json")
    added = world.upsert("profile", "chat_copy", {**chat, "name": "chat_copy"})
    assert added.accepted is True and added.outcome == "written" and added.version == 2
    assert "chat_copy" in world.configuration.profiles and world.path(
        "profiles",
        "chat_copy.json",
    ).is_file()
    changed = world.upsert(
        "profile",
        "chat_copy",
        {**chat, "name": "chat_copy", "models": "claude_mixed"},
    )
    assert changed.accepted is True and world.version == 3
    assert world.json("profiles", "chat_copy.json")["models"] == "claude_mixed"
    removed = world.definitions.remove_definition("profile", "chat_copy")
    assert removed.accepted is True and removed.outcome == "removed" and "chat_copy" not in world.configuration.profiles
    assert not world.path("profiles", "chat_copy.json").exists()


def test_a_profile_that_does_not_validate_is_refused_with_the_problems_and_nothing_changes(world):
    chat = world.json("profiles", "chat.json")
    refused = world.upsert("profile", "broken", {**chat, "name": "broken", "flow": "no_such_flow"})
    assert refused.accepted is False and refused.outcome == "refused" and refused.problems
    assert any("broken" in problem for problem in refused.problems)
    assert not world.path("profiles", "broken.json").exists() and world.version == 1


def test_an_edit_that_breaks_a_profile_that_worked_is_refused_and_the_file_is_as_it_was(world):
    before = world.path("profiles", "chat.json").read_text(encoding="utf-8")
    chat = world.json("profiles", "chat.json")
    refused = world.upsert("profile", "chat", {**chat, "models": "no_such_set"})
    assert refused.accepted is False and world.path(
        "profiles",
        "chat.json",
    ).read_text(encoding="utf-8") == before and world.version == 1


def test_the_default_profile_cannot_be_removed(world):
    refused = world.definitions.remove_definition("profile", "default")
    assert refused.accepted is False and any("default" in problem for problem in refused.problems)
    assert world.path("profiles", "default.json").is_file() and world.version == 1


def test_the_name_inside_a_definition_must_be_the_name_it_is_given(world):
    chat = world.json("profiles", "chat.json")
    refused = world.upsert("profile", "other", {**chat, "name": "chat"})
    assert refused.accepted is False and not world.path("profiles", "other.json").exists()


# ---- flows, steps and model sets --------------------------------------------------------------------------------------------------------

def test_a_flow_that_a_profile_still_needs_cannot_be_removed(world):
    refused = world.definitions.remove_definition("flow", "conversation")
    assert refused.accepted is False and refused.problems
    assert world.path("flows", "conversation.json").is_file() and world.version == 1


def test_a_flow_is_added_and_then_removed_when_nothing_needs_it(world):
    conversation = world.json("flows", "conversation.json")
    added = world.upsert("flow", "conversation_copy", {**conversation, "name": "conversation_copy"})
    assert added.accepted is True and "conversation_copy" in world.configuration.flows
    removed = world.definitions.remove_definition("flow", "conversation_copy")
    assert removed.accepted is True and "conversation_copy" not in world.configuration.flows


def test_a_step_is_edited_and_one_that_a_flow_needs_cannot_be_removed(world):
    step = world.json("step_defs", "draft_writer.json")
    changed = world.upsert(
        "step",
        "draft_writer",
        {**step, "about": "A new sentence about the draft writer."},
    )
    assert changed.accepted is True and world.configuration.steps["draft_writer"].about == "A new sentence about the draft writer."
    refused = world.definitions.remove_definition("step", "draft_writer")
    assert refused.accepted is False and world.path("step_defs", "draft_writer.json").is_file()


def test_a_step_that_names_a_prompt_that_does_not_exist_is_refused(world):
    step = world.json("step_defs", "draft_writer.json")
    refused = world.upsert(
        "step",
        "draft_writer_2",
        {
            **step,
            "name": "draft_writer_2",
            "prompt": {**step["prompt"], "file": "prompts/nothing_here.txt"},
        },
    )
    assert refused.accepted is False and not world.path("step_defs", "draft_writer_2.json").exists()


def test_a_model_set_is_added_and_one_a_profile_uses_cannot_be_removed(world):
    proven = world.json("model_sets", "proven.json")
    added = world.upsert("model_set", "proven_copy", {**proven, "name": "proven_copy"})
    assert added.accepted is True and "proven_copy" in world.configuration.model_sets
    refused = world.definitions.remove_definition("model_set", "proven")
    assert refused.accepted is False and world.path("model_sets", "proven.json").is_file()
    assert world.definitions.remove_definition("model_set", "proven_copy").accepted is True


# ---- MCP servers ------------------------------------------------------------------------------------------------------------------------

def test_an_mcp_server_is_added_and_removed_in_its_own_file(world):
    settings = world.json("mcps", "dynamics_microservice.json")["dynamics_microservice"]
    added = world.upsert("mcp_server", "fetch_two", settings)
    assert added.accepted is True and world.json(
        "mcps",
        "fetch_two.json",
    ) == {"fetch_two": settings}
    assert "fetch_two" in world.copy.service.current().assembly.server_names
    removed = world.definitions.remove_definition("mcp_server", "fetch_two")
    assert removed.accepted is True and not world.path("mcps", "fetch_two.json").exists()


def test_an_mcp_server_a_profile_still_uses_cannot_be_removed(world):
    refused = world.definitions.remove_definition("mcp_server", "dynamics_microservice")
    assert refused.accepted is False and "dynamics_microservice" in world.json(
        "mcps",
        "dynamics_microservice.json",
    )


def test_a_server_that_is_a_key_of_an_existing_file_is_changed_in_that_file(world):
    settings = world.json("mcps", "dynamics_microservice.json")["dynamics_microservice"]
    changed = world.upsert(
        "mcp_server",
        "dynamics_microservice",
        {**settings, "allowed_tools": [*settings["allowed_tools"], "order_status_two"]},
    )
    assert changed.accepted is True and world.json(
        "mcps",
        "dynamics_microservice.json",
    )["dynamics_microservice"]["allowed_tools"][-1] == "order_status_two"


# ---- prompts, the fields of the state and the price lists -------------------------------------------------------------------------------

def test_a_prompt_is_edited_and_the_next_snapshot_has_the_new_text(world):
    name = "prompts/7_drawf_writter.txt"
    changed = world.upsert("prompt", name, "A brand new prompt text for the draft writer.\n")
    assert changed.accepted is True and world.path(
        "prompts",
        "7_drawf_writter.txt",
    ).read_text(encoding="utf-8") == "A brand new prompt text for the draft writer.\n"
    assert "A brand new prompt text" in world.configuration.step_prompts["draft_writer"].text
    assert world.upsert("prompt", name, "   ").accepted is False


def test_a_prompt_a_step_still_uses_cannot_be_removed_and_a_new_one_can_be_added_and_removed(world):
    assert world.definitions.remove_definition(
        "prompt",
        "prompts/7_drawf_writter.txt",
    ).accepted is False
    assert world.upsert("prompt", "prompts/extra.txt", "Some text.").accepted is True
    assert world.definitions.remove_definition("prompt", "prompts/extra.txt").accepted is True


def test_a_prompt_name_cannot_leave_the_prompts_folder(world):
    assert world.upsert("prompt", "prompts/../profiles/x.txt", "x").accepted is False
    assert world.upsert("prompt", "other/x.txt", "x").accepted is False


def test_the_catalog_of_fields_is_edited_and_cannot_be_removed_while_profiles_need_it(world):
    document = world.json("config", "state_fields.json")
    changed = world.upsert("state_fields", "state_fields", document)
    assert changed.accepted is True
    refused = world.definitions.remove_definition("state_fields", "state_fields")
    assert refused.accepted is False and world.path("config", "state_fields.json").is_file()


def test_a_price_list_is_checked_as_a_price_list_and_does_not_need_a_reload(world):
    prices = world.json("config", "other_models.json")
    changed = world.upsert("price_list", "other_models", prices)
    assert changed.accepted is True and world.version == 1
    refused = world.upsert("price_list", "other_models", {"models": [{"id": ""}]})
    assert refused.accepted is False and world.json("config", "other_models.json") == prices


# ---- reading and listing, and what is not a definition ---------------------------------------------------------------------------------

def test_a_definition_is_read_and_a_kind_is_listed(world):
    listed = world.definitions.list_definitions("profile")
    assert listed.accepted is True and "default" in listed.names and listed.version == 1
    found = world.definitions.read_definition("profile", "chat")
    assert found.accepted is True and found.content["name"] == "chat"
    assert world.definitions.read_definition("profile", "nobody").outcome == "not_found"
    assert world.definitions.remove_definition("profile", "nobody").outcome == "not_found"


def test_an_unknown_kind_and_a_name_that_is_not_a_name_are_refused(world):
    assert world.definitions.list_definitions("cheese").outcome == "unknown_kind"
    assert world.upsert("cheese", "x", {}).outcome == "unknown_kind"
    assert world.upsert("profile", "../x", {"flow": "conversation"}).accepted is False
    assert world.upsert("profile", "x", ["not", "an", "object"]).accepted is False
    assert world.upsert("profile", "_hidden", {"flow": "conversation"}).accepted is False


def test_every_change_is_made_before_the_next_message_so_the_watcher_has_nothing_left_to_do(world):
    from engine.infrastructure.inbound.config_watch.config_watch_handler import ConfigWatchHandler
    watcher = ConfigWatchHandler(world.copy.source, world.copy.service)
    chat = world.json("profiles", "chat.json")
    world.upsert("profile", "chat_copy", {**chat, "name": "chat_copy"})
    watcher._last_fingerprint = world.copy.source.fingerprint()
    assert watcher.check_once() is False and world.version == 2


# ---- T-13.7: create-only and the dependents ------------------------------------------------------------------------------------------------------------------

def _create(fixture, kind, name, content):
    return fixture.definitions.upsert_definition(DefinitionDTO(kind, name, content, True))


def _create_it(fixture, original, outcomes, lock):
    answer = _create(fixture, "profile", "chat_v2-0", {**original, "name": "chat_v2-0"})
    with lock:
        outcomes.append(answer.outcome)


def test_a_create_only_request_writes_a_new_definition_and_a_second_one_with_the_same_name_is_refused_as_existing(tmp_path):
    fixture = Fixture(tmp_path)
    original = fixture.json("profiles", "chat.json")
    first = _create(fixture, "profile", "chat_v1-0", {**original, "name": "chat_v1-0"})
    assert first.accepted is True and first.outcome == "written" and fixture.version == 2
    taken = _create(
        fixture,
        "profile",
        "chat_v1-0",
        {**original, "name": "chat_v1-0", "about": "Other."},
    )
    assert (
        taken.accepted,
        taken.outcome,
        taken.version,
    ) == (
        False,
        "exists",
        2,
    ) and "already" in taken.message
    assert fixture.json("profiles", "chat_v1-0.json").get("about") == original.get("about")


def test_create_only_on_an_original_leaves_it_and_the_version_alone(tmp_path):
    fixture = Fixture(tmp_path)
    before = fixture.json("profiles", "chat.json")
    version = fixture.version
    refused = _create(fixture, "profile", "chat", {**before, "about": "x"})
    assert refused.outcome == "exists" and fixture.json(
        "profiles",
        "chat.json",
    ) == before and fixture.version == version


def test_two_create_only_requests_for_the_same_name_at_the_same_time_create_it_once(tmp_path):
    import threading

    fixture = Fixture(tmp_path)
    original = fixture.json("profiles", "chat.json")
    outcomes = []
    lock = threading.Lock()
    threads = []
    for worker in range(6):
        threads.append(threading.Thread(
            target=_create_it,
            args=(fixture, original, outcomes, lock),
        ))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(outcomes) == ["exists"] * 5 + ["written"] and fixture.version == 2


def test_a_create_only_request_for_a_new_name_that_does_not_validate_is_refused_and_writes_nothing(tmp_path):
    fixture = Fixture(tmp_path)
    bad = {**fixture.json("profiles", "chat.json"), "name": "chat_v3-0", "flow": "no_such_flow"}
    answer = _create(fixture, "profile", "chat_v3-0", bad)
    assert answer.outcome == "refused" and answer.problems and not fixture.path(
        "profiles",
        "chat_v3-0.json",
    ).exists()


def test_the_dependents_of_a_definition_are_its_users_sorted_and_a_missing_one_is_not_found(tmp_path):
    fixture = Fixture(tmp_path)
    answer = fixture.definitions.dependents_of("step", "triage_specialist")
    assert answer.accepted is True and answer.outcome == "dependents" and "flow/special" in answer.names and list(answer.names) == sorted(answer.names)
    assert fixture.definitions.dependents_of("step", "nothing").outcome == "not_found"
    assert fixture.definitions.dependents_of("cheese", "x").outcome == "unknown_kind"
    created = _create(
        fixture,
        "flow",
        "conversation_v1-0",
        {**fixture.json("flows", "conversation.json"), "name": "conversation_v1-0"},
    )
    assert created.accepted is True
    assert fixture.definitions.dependents_of("flow", "conversation_v1-0").names == ()
    assert fixture.definitions.dependents_of("flow", "conversation").names == ("profile/chat",)
