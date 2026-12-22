"""The small parts of the MCP adapter: masking, the text of a result, the limits, the servers that can be used, and the quiet libraries (ported from `old/tests/test_mcp_masking.py`,
`test_mcp_server_and_results.py` and `test_mcp_config.py`)."""
import logging

import httpx
import pytest

from engine.application.dtos.outbound.tools import McpServer
from engine.application.mappers.outbound.tools.tool_answer_mapper import content_as_text
from engine.infrastructure.outbound.mcp.connection import call_result
from engine.infrastructure.outbound.mcp.connection.mcp_limits import CALL_TIMEOUT_VARIABLE, DEFAULT_CALL_TIMEOUT_SECONDS, FAILED_LISTING_TTL_SECONDS, LIST_TIMEOUT_SECONDS, McpLimits
from engine.infrastructure.outbound.mcp.execution.masking import HIDDEN, mask_personal_columns, masking_enabled
from engine.infrastructure.outbound.mcp.quiet_libraries import CHATTY_LIBRARIES, quiet_client_libraries
from engine.infrastructure.outbound.mcp.reachable_servers import ReachableServers
from tests.support.fakes import FakeSettings
from tests.engine.infrastructure.outbound.mcp.harness import server_of
from tests.support.flat_resources import RESOURCES_VIEW

META = "returned: 2\ntotal: 2\ncoverage: x\n\n"


# ---- masking -----------------------------------------------------------------------------------------------------------------------------------

def test_the_customer_name_column_of_an_order_list_is_hidden():
    text = META + "No.|Status|Amount|Sell-to Customer Name\nSO-1|Open|10|ACME\nSO-2|Open|20|BETA"
    assert mask_personal_columns(text) == META + f"No.|Status|Amount|Sell-to Customer Name\nSO-1|Open|10|{HIDDEN}\nSO-2|Open|20|{HIDDEN}"


def test_the_card_hides_name_and_search_name_and_keeps_the_rest():
    text = "returned: 1\n\nNo.|Name|Search Name|Currency Code|Blocked\nC-1|ACME|ACME INC|EUR|No"
    assert mask_personal_columns(text) == f"returned: 1\n\nNo.|Name|Search Name|Currency Code|Blocked\nC-1|{HIDDEN}|{HIDDEN}|EUR|No"


@pytest.mark.parametrize(
    "header",
    [
        "E-Mail",
        "Email",
        "Phone No.",
        "Mobile Phone No.",
        "Fax No.",
        "Address",
        "City",
        "Post Code",
        "Contact",
        "VAT Registration No.",
        "IBAN",
        "Bill-to Name",
        "Ship-to Name",
    ],
)
def test_other_personal_headers_are_hidden(header):
    assert mask_personal_columns(f"\nNo.|{header}\nC-1|secret") == f"\nNo.|{header}\nC-1|{HIDDEN}"


@pytest.mark.parametrize(
    "header",
    [
        "No.",
        "Status",
        "Document Date",
        "Amount",
        "Currency Code",
        "External Document No.",
        "Description",
        "Item No.",
    ],
)
def test_codes_dates_amounts_and_states_are_kept(header):
    text = f"\nNo.|{header}\nC-1|keep"
    assert mask_personal_columns(text) == text


def test_an_empty_cell_stays_empty_and_a_short_row_does_not_break():
    text = "\nNo.|Name|Amount\nC-1||5\nC-2"
    assert mask_personal_columns(text) == text


def test_each_table_has_its_own_header():
    text = "\nNo.|Name\nC-1|ACME\n\nNo.|Status\nC-1|Open"
    assert mask_personal_columns(text) == f"\nNo.|Name\nC-1|{HIDDEN}\n\nNo.|Status\nC-1|Open"


def test_text_without_a_table_is_unchanged():
    for text in (
        "status: running\njob_id: job-1\nnext_offset: 0",
        "error (input): bad customer",
        "",
    ):
        assert mask_personal_columns(text) == text


@pytest.mark.parametrize(
    "switch_text, enabled",
    [
        (None, True),
        ("1", True),
        ("0", False),
        ("false", False),
        ("off", False),
        ("no", False),
        (" OFF ", False),
    ],
)
def test_the_switch(switch_text, enabled):
    settings_values = {}
    if switch_text is not None:
        settings_values = {"AI_AGENT_MASK_PERSONAL_DATA": switch_text}
    assert masking_enabled(FakeSettings(settings_values)) is enabled


# ---- the text of a result ----------------------------------------------------------------------------------------------------------------------------

def test_the_kind_of_a_tool_error_is_read_from_its_text():
    assert call_result.error_kind("error (retry_later): busy") == "retry_later" and call_result.error_kind("all fine") is None
    assert call_result.RETRYABLE_KINDS == ("retry_later",)


def test_a_timeout_is_known_alone_or_inside_a_group_and_a_mixed_group_is_not_one():
    assert call_result.is_timeout(TimeoutError()) and call_result.is_timeout(httpx.ReadTimeout("x"))
    assert call_result.is_timeout(BaseExceptionGroup(
        "g",
        [TimeoutError(), httpx.ConnectTimeout("x")],
    ))
    assert not call_result.is_timeout(BaseExceptionGroup(
        "g",
        [TimeoutError(), ConnectionError()],
    )) and not call_result.is_timeout(ValueError())


def test_an_error_is_told_by_its_class_names_never_by_its_text():
    assert call_result.error_types(ConnectionError("http://secret-host")) == "ConnectionError"
    assert call_result.error_types(BaseExceptionGroup(
        "g",
        [ConnectionError("a"), ValueError("b"), ConnectionError("c")],
    )) == "ConnectionError,ValueError"


def test_the_text_of_a_content_item_is_its_text_or_its_str():
    from types import SimpleNamespace
    from mcp.types import TextContent
    assert content_as_text(TextContent(
        type="text",
        text="hello",
    )) == "hello" and content_as_text(5) == "5"
    assert content_as_text(SimpleNamespace(other=1)).startswith("namespace")


# ---- the limits -----------------------------------------------------------------------------------------------------------------------------------------

def test_the_call_limit_is_30_seconds_by_default_and_listing_stays_at_10():
    assert McpLimits(FakeSettings()).call_timeout_seconds() == DEFAULT_CALL_TIMEOUT_SECONDS == 30 and LIST_TIMEOUT_SECONDS == 10 and FAILED_LISTING_TTL_SECONDS == 60


@pytest.mark.parametrize("limit_text", ["abc", "0", "-1", "nan", "inf", " "])
def test_an_invalid_call_limit_falls_back_to_the_default(limit_text):
    assert McpLimits(FakeSettings({CALL_TIMEOUT_VARIABLE: limit_text})).call_timeout_seconds() == 30


def test_the_call_limit_can_be_set_and_is_read_each_time():
    settings = FakeSettings({CALL_TIMEOUT_VARIABLE: "12.5"})
    limits = McpLimits(settings)
    assert limits.call_timeout_seconds() == 12.5
    settings.set(CALL_TIMEOUT_VARIABLE, "3")
    assert limits.call_timeout_seconds() == 3


# ---- the servers that can be used ------------------------------------------------------------------------------------------------------------------------

def test_sse_and_streamable_http_are_supported_and_a_program_server_is_left_out():
    program = McpServer.from_dict("fetch", {"type": "stdio", "command": "docker"})
    usable, problems = ReachableServers.split([
        server_of({}, "a"),
        server_of({"type": "sse"}, "b"),
        program,
    ])
    assert [usable_server.name.value for usable_server in usable] == [
        "a",
        "b",
    ] and problems == {"fetch": "the type 'stdio' is not supported"}


def test_a_server_whose_url_variable_is_not_set_is_left_out_by_name_and_the_others_stay():
    usable, problems = ReachableServers.split([
        server_of({"url": "${DYNAMICS_MCP_URL}"}, "dyn"),
        server_of({}, "other"),
    ])
    assert [usable_server.name.value for usable_server in usable] == ["other"] and "url is not set" in problems["dyn"] and "DYNAMICS_MCP_URL" not in problems["dyn"]


def test_a_url_with_a_variable_in_the_middle_that_is_not_set_is_also_left_out():
    assert ReachableServers.problem_of(server_of({"url": "http://${HOST}:8080/mcp"})) != ""


def test_the_shipped_dynamics_server_is_offered_when_its_url_is_set_and_left_out_when_it_is_not():
    from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
    from tests.support.assembly import ROOT
    for settings, offered in (({"DYNAMICS_MCP_URL": "http://placeholder/mcp"}, True), ({}, False)):
        loaded = FileConfigSource(
            str(RESOURCES_VIEW),
            FakeSettings(settings),
        ).load_mcp_servers()
        dynamics_servers = []
        for server_name, server_config in loaded.items.items():
            if server_name == "dynamics_microservice":
                dynamics_servers.append(McpServer.from_dict(
                    server_name,
                    server_config,
                ))
        usable, _ = ReachableServers.split(dynamics_servers)
        assert bool(usable) is offered


# ---- the libraries under the client --------------------------------------------------------------------------------------------------------------------

def test_the_libraries_under_the_client_are_kept_at_warning_whatever_the_log_level_says():
    for name in CHATTY_LIBRARIES:
        logging.getLogger(name).setLevel(logging.DEBUG)
    quiet_client_libraries()
    assert all(logging.getLogger(name).level == logging.WARNING for name in CHATTY_LIBRARIES) and set(CHATTY_LIBRARIES) == {
        "httpx",
        "httpcore",
        "mcp.client",
    }


def test_the_client_manager_quiets_them_when_it_is_imported():
    import importlib
    from engine.infrastructure.outbound.mcp.connection import client_manager
    logging.getLogger("httpx").setLevel(logging.DEBUG)
    importlib.reload(client_manager)
    assert logging.getLogger("httpx").level == logging.WARNING
