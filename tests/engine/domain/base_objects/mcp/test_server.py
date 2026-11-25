"""T-09.5: the MCP server of a file of `mcps/` (base_objects/mcp: McpServer, Transport, JobSettings, ServerName). The rules about the job settings are
the ones of the old `job_protocol_problem` (infrastructure/outbound/mcp/jobs/settings.py), minus which protocol names exist (that is the code that
follows jobs). The four real files of `mcps/` are a contract."""
import dataclasses
import glob
import json
import os

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.mcp import McpServer
from engine.domain.base_objects.mcp.mcp import KNOWN_KEYS
from engine.domain.base_objects.mcp.value_objects.job_settings import NO_JOBS, JobSettings
from engine.domain.base_objects.mcp.value_objects.server_name import ServerName
from engine.domain.base_objects.mcp.value_objects.transport import Transport
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT

HTTP = {"type": "streamable_http", "url": "http://x.invalid/mcp"}


class TestTransport:
    def test_a_server_is_reached_by_one_of_three_ways(self):
        transport_values = []
        for transport in Transport:
            transport_values.append(transport.value)
        assert transport_values == ["sse", "streamable_http", "stdio"]

    def test_only_a_program_is_not_reached_by_a_url(self):
        assert Transport.SSE.reaches_by_url and Transport.STREAMABLE_HTTP.reaches_by_url and not Transport.STDIO.reaches_by_url

    @pytest.mark.parametrize("transport_text", ["", "http", "SSE", None])
    def test_another_type_is_refused_and_the_valid_ones_are_listed(self, transport_text):
        with pytest.raises(InvalidValue, match="sse, streamable_http, stdio"):
            Transport.of(transport_text)


class TestJobSettings:
    def test_a_server_has_no_jobs_unless_it_says_so(self):
        jobs = JobSettings()
        assert jobs.protocol == NO_JOBS == "none" and not jobs.follows_jobs and jobs.to_config() == {} and jobs.named_tools() == []

    def test_a_protocol_needs_a_read_tool(self):
        with pytest.raises(InvalidValue, match="job_protocol 'dynamics_v1' needs a job_read_tool"):
            JobSettings(protocol="dynamics_v1")
        assert JobSettings(protocol="dynamics_v1", read_tool="get_job_result").follows_jobs

    def test_the_cancel_and_the_recall_tools_are_optional(self):
        jobs = JobSettings("dynamics_v1", "read", "cancel", ["a", "b"])
        assert jobs.cancel_tool == "cancel" and jobs.recall_tools == ("a", "b")
        assert jobs.named_tools() == [
            ("job_read_tool", "read"),
            ("job_cancel_tool", "cancel"),
            ("job_recall_tools", "a"),
            ("job_recall_tools", "b"),
        ]

    @pytest.mark.parametrize(
        "kwargs, message",
        [
            ({"protocol": ""}, "job_protocol must be a name"),
            ({"protocol": 3}, "job_protocol must be a name"),
            ({"protocol": "p", "read_tool": ""}, "job_read_tool must be a tool name"),
            (
                {"protocol": "p", "read_tool": "r", "cancel_tool": 3},
                "job_cancel_tool must be a tool name",
            ),
            (
                {"protocol": "p", "read_tool": "r", "recall_tools": "a"},
                "job_recall_tools must be a list of tool names",
            ),
            (
                {"protocol": "p", "read_tool": "r", "recall_tools": ["a", ""]},
                "job_recall_tools must be a list of tool names",
            ),
        ],
    )
    def test_a_wrong_setting_is_refused(self, kwargs, message):
        with pytest.raises(InvalidValue, match=message):
            JobSettings(**kwargs)

    def test_it_is_read_from_and_written_to_the_keys_of_a_server_config(self):
        config = {
            "job_protocol": "dynamics_v1",
            "job_read_tool": "read",
            "job_cancel_tool": "cancel",
            "job_recall_tools": ["a"],
        }
        assert JobSettings.from_config(config).to_config() == config
        assert JobSettings.from_config({}) == JobSettings()

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            JobSettings().protocol = "x"


class TestMcpServer:
    def test_a_server_that_is_reached_by_a_url(self):
        server = McpServer.from_dict("remote", HTTP)
        assert server.name == ServerName("remote") and server.transport is Transport.STREAMABLE_HTTP and server.url == HTTP["url"]
        assert server.command is None and server.args == () and server.allowed_tools is None and not server.jobs.follows_jobs

    def test_a_server_that_is_a_program(self):
        server = McpServer.from_dict(
            "local",
            {"type": "stdio", "command": "docker", "args": ["run", "-i"]},
        )
        assert server.command == "docker" and server.args == ("run", "-i") and server.url is None

    def test_the_type_is_stdio_when_the_file_says_none(self):
        assert McpServer.from_dict("local", {"command": "docker"}).transport is Transport.STDIO

    @pytest.mark.parametrize("transport", ["sse", "streamable_http"])
    @pytest.mark.parametrize("url", [None, "", "  "])
    def test_a_server_over_the_network_needs_a_url(self, transport, url):
        with pytest.raises(InvalidValue, match="needs a url"):
            McpServer.from_dict("remote", {"type": transport, "url": url})

    @pytest.mark.parametrize("command", [None, "", "  "])
    def test_a_program_needs_a_command(self, command):
        with pytest.raises(InvalidValue, match="needs a command"):
            McpServer.from_dict("local", {"type": "stdio", "command": command})

    def test_a_placeholder_for_a_variable_is_kept_as_written(self):
        assert McpServer.from_dict(
            "remote",
            {"type": "sse", "url": "${DYNAMICS_MCP_URL}"},
        ).url == "${DYNAMICS_MCP_URL}"

    @pytest.mark.parametrize("args", [["run", 3], "run -i", 3])
    def test_the_args_are_a_list_of_texts_a_text_is_not_split_into_letters(self, args):
        with pytest.raises(InvalidValue, match="args"):
            McpServer.from_dict("local", {"command": "docker", "args": args})

    def test_an_unknown_key_is_refused_a_typo_must_not_silently_do_nothing(self):
        with pytest.raises(InvalidValue, match="allowed_tool"):
            McpServer.from_dict("remote", {**HTTP, "allowed_tool": ["a"]})
        assert "allowed_tools" in KNOWN_KEYS

    def test_a_server_with_no_allowed_tools_allows_every_tool(self):
        assert McpServer.from_dict("remote", HTTP).allows_tool("anything")
        assert McpServer.from_dict("remote", {**HTTP, "allowed_tools": []}).allowed_tools is None

    def test_a_server_with_allowed_tools_allows_only_those(self):
        server = McpServer.from_dict("remote", {**HTTP, "allowed_tools": ["a", "b"]})
        assert server.allowed_tools == (
            "a",
            "b",
        ) and server.allows_tool("a") and not server.allows_tool("run_query")

    @pytest.mark.parametrize("tools", ["customer_orders", [""], ["a", 3], 3])
    def test_allowed_tools_is_a_list_of_names_a_text_is_not_split_into_letters(self, tools):
        with pytest.raises(InvalidValue, match="allowed_tools"):
            McpServer.from_dict("remote", {**HTTP, "allowed_tools": tools})

    JOBS = {
        "job_protocol": "dynamics_v1",
        "job_read_tool": "get_job_result",
        "job_cancel_tool": "cancel_job",
        "job_recall_tools": ["order_shipments"],
    }

    def test_the_tools_of_the_jobs_must_be_allowed_tools(self):
        allowed = ["get_job_result", "cancel_job", "order_shipments"]
        assert McpServer.from_dict(
            "s",
            {**HTTP, **self.JOBS, "allowed_tools": allowed},
        ).jobs.follows_jobs
        for setting, tool in (
            ("job_read_tool", "get_job_result"),
            ("job_cancel_tool", "cancel_job"),
            ("job_recall_tools", "order_shipments"),
        ):
            allowed_without_tool = []
            for allowed_tool in allowed:
                if allowed_tool != tool:
                    allowed_without_tool.append(allowed_tool)
            with pytest.raises(InvalidValue, match=f"{setting} '{tool}' is not in allowed_tools"):
                McpServer.from_dict(
                    "s",
                    {
                        **HTTP,
                        **self.JOBS,
                        "allowed_tools": allowed_without_tool + ["other"],
                    },
                )

    def test_with_no_allowed_tools_the_tools_of_the_jobs_are_not_checked(self):
        assert McpServer.from_dict("s", {**HTTP, **self.JOBS}).jobs.read_tool == "get_job_result"

    def test_a_server_with_no_jobs_ignores_where_its_other_tools_are(self):
        assert McpServer.from_dict("s", {**HTTP, "allowed_tools": ["a"]}).jobs == JobSettings()

    def test_a_file_has_one_server_or_more_each_under_its_name(self):
        servers = McpServer.many_from_dict({
            "one": HTTP,
            "two": {"type": "sse", "url": "http://y.invalid"},
        })
        server_names = []
        for server in servers:
            server_names.append(server.name.value)
        assert server_names == [
            "one",
            "two",
        ] and servers[1].transport is Transport.SSE

    def test_a_blank_name_is_refused(self):
        with pytest.raises(InvalidValue, match="Server name cannot be empty"):
            McpServer.from_dict("  ", HTTP)

    def test_it_is_written_as_a_file_has_it_and_read_back(self):
        config = {
            **HTTP,
            "allowed_tools": ["get_job_result", "cancel_job", "order_shipments"],
            **self.JOBS,
        }
        server = McpServer.from_dict("s", config)
        assert server.to_dict() == config and McpServer.from_dict(
            "s",
            server.to_dict(),
        ) == server

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            McpServer.from_dict("s", HTTP).url = "other"


class TestTheServersOfTheRepository:
    """The files of `mcps/` are a contract: every one loads, and each server is what the project says it is."""

    @pytest.fixture(scope="class")
    def servers(self):
        found = {}
        for path in sorted(glob.glob(os.path.join(PROJECT_ROOT, "resources", "mcps", "*.json"))):
            with open(path, encoding="utf-8") as handle:
                for server in McpServer.many_from_dict(json.load(handle)):
                    found[server.name.value] = server
        return found

    def test_there_are_four_servers_with_distinct_names(self, servers):
        assert set(servers) == {"aws_microservice", "dynamics_microservice", "fetch", "filesystem"}

    def test_each_one_is_written_and_read_back_the_same(self, servers):
        for name, server in servers.items():
            assert McpServer.from_dict(
                name,
                server.to_dict(),
            ) == server, name

    def test_the_servers_over_the_network_have_a_url_and_the_programs_a_command(self, servers):
        transports_by_name = {}
        for server_name, server in servers.items():
            transports_by_name[server_name] = server.transport.value
        assert transports_by_name == {
            "aws_microservice": "sse",
            "dynamics_microservice": "streamable_http",
            "fetch": "stdio",
            "filesystem": "stdio",
        }
        for server in servers.values():
            if server.transport.reaches_by_url:
                assert server.url
            else:
                assert server.command == "docker"

    def test_the_url_of_dynamics_is_a_placeholder_the_application_fills(self, servers):
        assert servers["dynamics_microservice"].url == "${DYNAMICS_MCP_URL}"

    def test_dynamics_follows_its_jobs_and_reads_only_ten_tools(self, servers):
        dynamics = servers["dynamics_microservice"]
        assert dynamics.jobs == JobSettings(
            "dynamics_v1",
            "get_job_result",
            "cancel_job",
            ("order_shipments", "shipment_status", "shipment_tracking"),
        )
        assert len(dynamics.allowed_tools) == 10 and dynamics.allows_tool("customer_orders") and not dynamics.allows_tool("run_query")

    def test_the_other_servers_have_no_jobs_and_no_limit_on_their_tools(self, servers):
        for name in ("aws_microservice", "fetch", "filesystem"):
            assert not servers[name].jobs.follows_jobs and servers[name].allowed_tools is None, name
