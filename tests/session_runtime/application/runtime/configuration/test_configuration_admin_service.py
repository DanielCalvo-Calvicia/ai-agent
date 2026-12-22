"""T-12.20: the admin side of the runtime forwards each request to the engine and gives the answer the error code of the HTTP contract."""
from session_runtime.application.dtos.outbound.configuration.reload_result_dto import ReloadResultDTO
from session_runtime.application.dtos.outbound.definitions.definition_dto import DefinitionDTO
from session_runtime.application.dtos.outbound.definitions.definition_result_dto import DefinitionResultDTO
from session_runtime.application.ports.outbound.configuration_port import ConfigurationPort
from session_runtime.application.ports.outbound.definitions_port import DefinitionsPort
from session_runtime.application.runtime.configuration.configuration_admin_service import ConfigurationAdminService


class ScriptedDefinitions(DefinitionsPort):
    """Answers every call with the result it was given and remembers what it was asked."""

    answer: DefinitionResultDTO
    calls: list

    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def upsert(self, definition):
        self.calls.append(("upsert", definition))
        return self.answer

    def remove(self, kind, name, pack=""):
        self.calls.append(("remove", kind, name, pack))
        return self.answer

    def read(self, kind, name, pack=""):
        self.calls.append(("read", kind, name, pack))
        return self.answer

    def names(self, kind, pack=""):
        self.calls.append(("names", kind, pack))
        return self.answer

    def dependents(self, kind, name, pack=""):
        self.calls.append(("dependents", kind, name, pack))
        return self.answer


class ScriptedConfiguration(ConfigurationPort):
    reload_result: ReloadResultDTO

    def __init__(self, reload_result):
        self.reload_result = reload_result

    def current(self):
        raise NotImplementedError

    def pin(self, version=None):
        raise NotImplementedError

    def unpin(self, version):
        raise NotImplementedError

    def snapshot(self, version):
        raise NotImplementedError

    def reload(self):
        return self.reload_result


def _service(definition_result, reload_result=None):
    definitions = ScriptedDefinitions(definition_result)
    return ConfigurationAdminService(
        definitions,
        ScriptedConfiguration(reload_result or ReloadResultDTO("unchanged", 1)),
    ), definitions


def test_a_definition_that_was_written_is_a_success_with_the_version_and_the_request_reaches_the_engine_whole():
    service, definitions = _service(DefinitionResultDTO(True, "written", 3))
    answer = service.upsert_definition("profile", "chat", {"flow": "conversation"})
    assert (answer.success, answer.error_code, answer.version) == (True, None, 3)
    assert definitions.calls == [(
        "upsert",
        DefinitionDTO("profile", "chat", {"flow": "conversation"}),
    )]


def test_each_way_a_request_can_be_refused_has_its_error_code():
    cases = {
        "refused": "INVALID_DEFINITION",
        "not_found": "DEFINITION_NOT_FOUND",
        "unknown_kind": "UNKNOWN_KIND",
        "exists": "DEFINITION_EXISTS",
        "pack_not_found": "PACK_NOT_FOUND",
        "pack_read_only": "PACK_READ_ONLY",
    }
    for outcome, code in cases.items():
        service, _ = _service(DefinitionResultDTO(
            False,
            outcome,
            1,
            message="no",
            problems=("a: b",),
        ))
        answer = service.remove_definition("profile", "x")
        assert (
            answer.success,
            answer.error_code,
            answer.problems,
        ) == (
            False,
            code,
            ("a: b",),
        ), outcome


def test_reading_and_listing_give_the_content_and_the_names():
    service, definitions = _service(DefinitionResultDTO(
        True,
        "found",
        1,
        content={"a": 1},
        names=("x", "y"),
    ))
    read = service.read_definition("flow", "f")
    listed = service.list_definitions("flow")
    assert read.content == {"a": 1} and listed.names == (
        "x",
        "y",
    ) and definitions.calls == [
        ("read", "flow", "f", ""),
        ("names", "flow", ""),
    ]


def test_a_reload_that_was_refused_is_an_error_with_its_reason_and_the_status():
    refused = ReloadResultDTO("refused", 4, reason="the 'default' profile cannot run")
    answer = _service(
        DefinitionResultDTO(True, "listed", 1),
        refused,
    )[0].reload_configuration()
    assert (
        answer.success,
        answer.error_code,
        answer.status,
        answer.version,
    ) == (
        False,
        "RELOAD_REFUSED",
        "refused",
        4,
    )
    assert "default" in answer.message


def test_a_reload_that_swapped_is_a_success():
    swapped = ReloadResultDTO("swapped", 2)
    answer = _service(
        DefinitionResultDTO(True, "listed", 1),
        swapped,
    )[0].reload_configuration()
    assert (
        answer.success,
        answer.error_code,
        answer.status,
        answer.version,
    ) == (
        True,
        None,
        "swapped",
        2,
    )


def test_a_create_only_request_reaches_the_engine_with_its_flag_and_an_existing_name_is_its_own_error():
    service, definitions = _service(DefinitionResultDTO(
        False,
        "exists",
        1,
        message="there is already one",
    ))
    answer = service.upsert_definition("profile", "x_v1.0", {"name": "x_v1.0"}, True)
    assert (answer.success, answer.error_code) == (False, "DEFINITION_EXISTS")
    assert definitions.calls[0][1].create_only is True and definitions.calls[0][1].name == "x_v1.0"
    service.upsert_definition("profile", "y", {})
    assert definitions.calls[1][1].create_only is False


def test_the_dependents_of_a_definition_are_its_names_and_a_missing_one_is_not_found():
    service, definitions = _service(DefinitionResultDTO(
        True,
        "dependents",
        3,
        names=("flow/special", "profile/chat"),
    ))
    answer = service.dependents_of("step", "triage_specialist")
    assert (
        answer.success,
        answer.names,
        answer.version,
    ) == (
        True,
        ("flow/special", "profile/chat"),
        3,
    )
    assert definitions.calls == [("dependents", "step", "triage_specialist", "")]
    missing, _ = _service(DefinitionResultDTO(False, "not_found", 3, message="no"))
    assert missing.dependents_of("step", "nothing").error_code == "DEFINITION_NOT_FOUND"
