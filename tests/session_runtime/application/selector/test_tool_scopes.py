"""T-10.4: the tools a step may use for a profile: every level that is set allows them (the cases of `old/tests/test_profile_tools.py`, PR-005 section 5, T-05.13)."""
from session_runtime.application.selector.tool_scopes import ToolScopes
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.profile.profile import Profile
from tests.application.fakes import FakeMcpTools

FLOW = {
    "steps": [
        "triage",
        {"step": "project_manager", "tools": {"tools": ["dynamics.customer_card"]}},
        "writer",
    ],
    "result_from": "writer",
}


def _profile(**profile_fields):
    return Profile.from_dict({"flow": "special", **profile_fields}, "default")


def _flow(**changes):
    return Flow.from_dict({**FLOW, **changes}, "special")


def _tool(name):
    return ToolDefinition.of(name, "d", {"type": "object"})


def test_no_level_sets_a_limit_so_the_scope_is_unlimited_for_every_step():
    scopes = ToolScopes(
        _profile(),
        _flow(),
    )
    assert scopes.scope_of().unlimited and scopes.scope_of("triage").unlimited and scopes.scope_of("writer").unlimited


def test_the_profile_level_limits_every_step():
    scopes = ToolScopes(
        _profile(tools={"servers": ["dynamics"]}),
        _flow(),
    )
    assert scopes.scope_of("triage").allows(
        "dynamics",
        "x",
    ) and not scopes.scope_of("triage").allows(
        "aws",
        "x",
    )


def test_the_levels_are_added_so_each_one_must_allow_the_tool():
    scopes = ToolScopes(
        _profile(tools={"servers": ["dynamics"]}),
        _flow(),
    )
    step = scopes.scope_of("project_manager")
    assert step.allows(
        "dynamics",
        "customer_card",
    ) and not step.allows(
        "dynamics",
        "customer_orders",
    )


def test_the_flow_file_tools_and_the_profile_entry_for_the_flow_both_apply():
    scopes = ToolScopes(
        _profile(flows={"special": {"tools": {"servers": ["a", "b"]}}}),
        _flow(tools={"servers": ["b", "c"]}),
    )
    scope = scopes.scope_of("triage")
    assert scope.allows("b", "x") and not scope.allows("a", "x") and not scope.allows("c", "x")


def test_a_profile_entry_for_another_flow_does_not_apply():
    scopes = ToolScopes(
        _profile(flows={"conversation": {"tools": {"servers": []}}}),
        _flow(),
    )
    assert scopes.scope_of("triage").unlimited


def test_the_override_of_a_step_applies_to_that_step_only():
    scopes = ToolScopes(
        _profile(overrides={"writer": {"tools": {"servers": []}}}),
        _flow(),
    )
    assert not scopes.scope_of("writer").allows(
        "dynamics",
        "x",
    ) and scopes.scope_of("triage").unlimited


def test_the_scope_of_the_whole_flow_has_no_step_level():
    scopes = ToolScopes(
        _profile(),
        _flow(),
    )
    assert scopes.scope_of(None).unlimited and not scopes.scope_of("project_manager").unlimited


def test_the_servers_a_step_may_use():
    scopes = ToolScopes(
        _profile(tools={"servers": ["dynamics"]}),
        _flow(),
    )
    assert scopes.server_names(["dynamics", "aws"], "triage") == ["dynamics"]
    assert ToolScopes(
        _profile(),
        _flow(),
    ).server_names(["dynamics", "aws"]) == ["dynamics", "aws"]


def test_the_servers_for_a_step_with_a_single_tool_named_include_only_its_server():
    scopes = ToolScopes(
        _profile(),
        _flow(),
    )
    assert scopes.server_names(["dynamics", "aws"], "project_manager") == ["dynamics"]


def test_an_unlimited_scope_gives_back_the_port_it_was_given_and_a_limited_one_wraps_it():
    inner = FakeMcpTools({"dynamics": [_tool("customer_card")], "aws": [_tool("list_buckets")]})
    assert ToolScopes(
        _profile(),
        _flow(),
    ).tools_for(inner, "triage") is inner
    scoped = ToolScopes(
        _profile(tools={"servers": ["dynamics"]}),
        _flow(),
    ).tools_for(
        inner,
        "triage",
    )
    assert scoped is not inner and scoped.list_tools("aws") == [] and len(scoped.list_tools("dynamics")) == 1


def test_without_a_port_there_is_nothing_to_scope():
    assert ToolScopes(
        _profile(tools={"servers": []}),
        _flow(),
    ).tools_for(None, "triage") is None


def test_the_servers_of_the_real_profiles_and_of_one_of_their_steps():
    """What `ProfileServers` answered for the tables of the documents (it was removed in T-11.3: this is `ToolScopes.server_names` on the real configuration)."""
    from tests.application.engine.profile.helpers import ASSEMBLED
    config = ASSEMBLED.configuration
    names = ASSEMBLED.server_names

    def servers(profile_name, step=None):
        profile = config.profiles[profile_name]
        return ToolScopes(
            profile,
            config.flow_of(profile),
        ).server_names(names, step)

    assert servers("dynamics") == ["dynamics_microservice"] and servers("default") == []
    assert servers(
        "dynamics",
        "project_manager",
    ) == ["dynamics_microservice"] and servers("chat") == []
    assert servers("special") == [name for name in names]
