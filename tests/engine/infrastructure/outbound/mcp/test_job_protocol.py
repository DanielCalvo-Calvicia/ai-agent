"""The job protocol seam (T-07.3, ADR-018): `none` by default, a name the registry knows, settings that must make sense (ported from `old/tests/test_mcp_job_protocol.py`).

The settings are checked by the domain (`McpServer`, `JobSettings`) and by `ReachableServers`, which is what the old `job_protocol_problem` did."""
from typing import Any, Dict, List

import pytest

from engine.application.dtos.outbound.tools import McpServer, ToolAnswer
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.infrastructure.outbound.mcp.jobs import registry as job_registry
from engine.infrastructure.outbound.mcp.jobs.protocol import DONE, NO_JOBS, JobProtocol, JobRef, NoJobs
from engine.infrastructure.outbound.mcp.jobs.registry import get_protocol, known_protocols
from engine.infrastructure.outbound.mcp.reachable_servers import ReachableServers
from tests.engine.infrastructure.outbound.mcp.harness import ScriptedManager, build, server_of

ANSWER = "returned: 1\njob_id: abc\nstatus: running\n\nNo.|Status\nPV-1|Open"   # looks like a job, and the server has none


class _Fake(JobProtocol):
    name = "fake"

    def detect(self, answer: str) -> List[JobRef]:
        return []

    def read_arguments(self, job: JobRef) -> Dict[str, Any]:
        return {"job_id": job.job_id}

    def state(self, answer: str) -> str:
        return DONE

    def merge(self, answer: str, results: List[str]) -> str:
        return answer

    def cancel_arguments(self, job: JobRef) -> Dict[str, Any]:
        return {"job_id": job.job_id}


@pytest.fixture
def fake_protocol(monkeypatch):
    monkeypatch.setitem(
        job_registry._PROTOCOLS,
        "fake",
        _Fake(),
    )


def test_the_registry_knows_none_and_refuses_any_other_name():
    assert NO_JOBS in known_protocols()
    assert isinstance(
        get_protocol(NO_JOBS),
        NoJobs,
    )
    for name in ("nope", "", None, 3, ["none"]):
        with pytest.raises(ValueError):
            get_protocol(name)


def test_none_finds_no_job_in_any_answer_and_says_every_answer_is_done():
    protocol = get_protocol(NO_JOBS)

    assert protocol.detect(ANSWER) == [] and protocol.detect("") == []
    assert protocol.state(ANSWER) == DONE and protocol.merge(ANSWER, ["x"]) == ANSWER
    assert protocol.read_arguments(JobRef("abc")) == {} and protocol.cancel_arguments(JobRef(
        "abc",
        5,
    )) == {}


def _problem(config):
    """Why a server of this config cannot be used: the domain refuses it, or the client does (an empty text when it can be used)."""
    try:
        return ReachableServers.problem_of(server_of(config))
    except InvalidValue as error:
        return str(error)


def test_a_server_without_the_field_is_none_and_needs_nothing_else():
    assert _problem({}) == "" and _problem({"job_protocol": "none", "job_read_tool": "read"}) == ""


@pytest.mark.parametrize(
    "config,reason",
    [
        ({"job_protocol": "nope", "job_read_tool": "r"}, "unknown job protocol"),
        ({"job_protocol": "fake"}, "needs a job_read_tool"),
        ({"job_protocol": "fake", "job_read_tool": ""}, "job_read_tool must be a tool name"),
        (
            {"job_protocol": "fake", "job_read_tool": "read", "job_cancel_tool": 7},
            "must be a tool name",
        ),
        (
            {"job_protocol": "fake", "job_read_tool": "read", "allowed_tools": ["other"]},
            "not in allowed_tools",
        ),
        (
            {
                "job_protocol": "fake",
                "job_read_tool": "read",
                "job_cancel_tool": "cancel",
                "allowed_tools": ["read"],
            },
            "not in allowed_tools",
        ),
        (
            {"job_protocol": "fake", "job_read_tool": "read", "job_recall_tools": "ship"},
            "must be a list of tool names",
        ),
        (
            {"job_protocol": "fake", "job_read_tool": "read", "job_recall_tools": ["ok", 3]},
            "must be a list of tool names",
        ),
        (
            {
                "job_protocol": "fake",
                "job_read_tool": "read",
                "job_recall_tools": ["ship"],
                "allowed_tools": ["read"],
            },
            "'ship' is not in allowed_tools",
        ),
    ],
)
def test_job_settings_that_cannot_work_are_named(fake_protocol, config, reason):
    assert reason in _problem(config)


def test_job_settings_that_work_have_no_problem(fake_protocol):
    assert _problem({"job_protocol": "fake", "job_read_tool": "read"}) == ""
    assert _problem({
        "job_protocol": "fake",
        "job_read_tool": "read",
        "job_recall_tools": ["ship"],
        "allowed_tools": ["read", "ship"],
    }) == ""
    assert _problem({
        "job_protocol": "fake",
        "job_read_tool": "read",
        "job_cancel_tool": "cancel",
        "allowed_tools": ["read", "cancel", "x"],
    }) == ""


def test_a_protocol_name_that_does_not_exist_is_named_by_the_client_not_the_domain():
    assert "unknown job protocol" in ReachableServers.problem_of(server_of({
        "job_protocol": "nope",
        "job_read_tool": "r",
    }))


def test_the_split_keeps_a_server_without_the_field_and_leaves_out_one_with_a_protocol_that_does_not_exist(fake_protocol):
    servers = [
        server_of({}, "plain"),
        server_of({"job_protocol": "fake", "job_read_tool": "read"}, "good"),
        server_of({"job_protocol": "nope", "job_read_tool": "read"}, "unknown"),
    ]
    usable, problems = ReachableServers.split(servers)
    assert [usable_server.name.value for usable_server in usable] == [
        "plain",
        "good",
    ] and list(problems) == ["unknown"]


def _execute(manager):
    built = build(manager, {"any_tool": "local"})
    return built.executor.call_tool("any_tool", {})


class _Manager(ScriptedManager):
    """A client manager whose tool answers `text`; its server has the settings given."""

    def __init__(self, text, server_config=None):
        super().__init__({"any_tool": [text]}, server_config)


def test_with_none_the_executor_returns_exactly_what_the_server_answered():
    for config in (None, {"job_protocol": "none"}):
        manager = _Manager(ANSWER, config)

        answer = _execute(manager)

        assert answer == ToolAnswer.success(ANSWER)
        assert [name for name, _ in manager.calls] == ["any_tool"]            # nothing was followed


def test_an_unknown_name_that_got_past_the_split_is_treated_as_none():
    manager = _Manager(ANSWER, {"job_protocol": "nope", "job_read_tool": "read"})

    assert _execute(manager) == ToolAnswer.success(ANSWER)
