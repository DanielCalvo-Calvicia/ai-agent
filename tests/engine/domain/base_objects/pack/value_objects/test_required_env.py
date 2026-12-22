import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.pack.value_objects.required_env import RequiredEnv


def test_a_pack_may_need_no_variable():
    assert len(RequiredEnv()) == 0


def test_the_names_are_kept_in_order():
    needed = RequiredEnv(("DYNAMICS_MCP_URL", "ANTHROPIC_API_KEY"))
    assert needed.values == ("DYNAMICS_MCP_URL", "ANTHROPIC_API_KEY")


@pytest.mark.parametrize(
    "name",
    [
        "dynamics_mcp_url",
        "1_URL",
        "MY-URL",
        "URL URL",
        "URL=https://x",
        "",
    ],
)
def test_a_name_must_be_written_like_an_environment_variable(name):
    with pytest.raises(InvalidValue):
        RequiredEnv((name,))


def test_a_name_listed_twice_is_refused():
    with pytest.raises(InvalidValue):
        RequiredEnv(("DYNAMICS_MCP_URL", "DYNAMICS_MCP_URL"))


def test_a_text_is_not_a_list_of_names():
    with pytest.raises(InvalidValue):
        RequiredEnv("DYNAMICS_MCP_URL")
